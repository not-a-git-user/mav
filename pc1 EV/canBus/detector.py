import can
import argparse
import sys
import json
from colorama import Fore, Style, init

parser = argparse.ArgumentParser()
parser.add_argument("input_file")
parser.add_argument("--verbose", action="store_true")
args = parser.parse_args()

valid_id_file = args.input_file
verbose_level = args.verbose

SENSOR_COLORS = {
    0x100: Fore.MAGENTA,
    0x200: Fore.WHITE,
    0x300: Fore.BLUE
}

try:
    init()
    bus = can.interface.Bus(interface='socketcan', channel='vcan0')
except OSError:
    print("Can't bind to vcan0 interface")
    sys.exit(1)


#### EXPORT FUNCTION
def export_alert(alert_type, msg, extra_data=None):
    alert_log = "alerts_live.json"
    alert_entry = {
        "timestamp": msg.timestamp,
        "type": alert_type,
        "id": hex(msg.arbitration_id),
        "data_raw": list(msg.data),
        "extra": extra_data
    }
    with open(alert_log, "a") as f:
        f.write(json.dumps(alert_entry) + "\n")


class IDCheck():
    def __init__(self, valid_nodes):
        self.valid_nodes = valid_nodes

    def check(self, msg):
        if msg.arbitration_id not in self.valid_nodes:
            single_value = int.from_bytes(msg.data[0:1], byteorder='big', signed=True)
            print(
                f"{Fore.RED}ALERT:\nUnauthorized Node DETECTED \n"
                f"ID: {hex(msg.arbitration_id)} \n"
                f"Data: {single_value} {Style.RESET_ALL}\n"
                )
            export_alert("UNAUTHORIZED_NODE", msg)
            return False
        return True

class TimeCheck():
    def __init__(self, valid_nodes):
        self.valid_nodes = valid_nodes
        self.last_node_time = {}

    def check(self, msg):
        arb_id = msg.arbitration_id
        current_time = msg.timestamp
        expected_interval = self.valid_nodes[arb_id]['interval']
        
        is_safe = True
        single_value = int.from_bytes(msg.data[0:1], byteorder='big', signed=True)


        # checking for time delta
        if arb_id in self.last_node_time:
            t_delta= current_time - self.last_node_time[arb_id]
        
            # data coming too fast. Flooding
            if t_delta <  expected_interval * 0.8:
                export_alert("FLOODING", msg, {"delta": t_delta, "limit": expected_interval * 0.8})
                print(
                    f"{Fore.RED}ALERT:\nFlooding / Bus War DETECTED \n"
                    f"Target ID: {hex(arb_id)} \n"
                    f"Data: {single_value}\n"
                    f"Delta: {t_delta:.4f}s (Limit: > {expected_interval * 0.8:.4f}s){Style.RESET_ALL}\n"
                )
                is_safe = False
                
            elif t_delta > expected_interval * 1.2:
                print(
                    f"{Fore.RED}ALERT:\nTiming Violation (Too Slow/Packet Loss) \n"
                    f"Target ID: {hex(arb_id)} \n"
                    f"Data: {single_value}\n"
                    f"Delta: {t_delta:.4f}s (Limit: < {expected_interval * 1.2:.4f}s){Style.RESET_ALL}\n"
                )
                export_alert("TIMING_VIOLATION", msg, {"delta": t_delta, "limit": expected_interval * 1.2})
                is_safe = False

        self.last_node_time[arb_id] = current_time
        return is_safe

class AllotedLimits():
    def __init__(self, valid_nodes):
        self.valid_nodes = valid_nodes

    def check(self, msg):
        arb_id = msg.arbitration_id
        limits = self.valid_nodes[arb_id]["limits"]
        min_limit = limits[0]
        max_limit = limits[1]
        
        
        try:
            value = int.from_bytes(msg.data[0:1], byteorder='big', signed=True)
        except IndexError:
            return True

        if not (min_limit <= value <= max_limit):
            print(
                f"{Fore.RED}ALERT:\nRange Violation DETECTED \n"
                f"Target ID: {hex(arb_id)} \n"
                f"Data: {value} (Allowed: {min_limit} to {max_limit}){Style.RESET_ALL}\n"
            )
            export_alert("RANGE_VIOLATION", msg, {"value": value, "limits": [min_limit, max_limit]})
            return False
            
        return True

class DeviationCheck():
    def __init__(self, valid_nodes):
        self.valid_nodes = valid_nodes
        self.stuck_counters = {} 
        self.MAX_STUCK_FRAMES = 5 

    def check(self, msg):
        arb_id = msg.arbitration_id
        
        if arb_id not in self.valid_nodes: return True # Skip invalid IDs
        limits = self.valid_nodes[arb_id]["limits"]
        min_limit = limits[0]
        max_limit = limits[1]

        try:
            val = int.from_bytes(msg.data[0:1], byteorder='big', signed=True)
        except IndexError:
            return True

        if arb_id not in self.stuck_counters:
            self.stuck_counters[arb_id] = 0

        is_pinned_high = (val >= max_limit - 1)
        is_pinned_low = (val <= min_limit + 1)

        if is_pinned_high or is_pinned_low:
            self.stuck_counters[arb_id] += 1
        else:
            self.stuck_counters[arb_id] = 0

        if self.stuck_counters[arb_id] > self.MAX_STUCK_FRAMES:
            print(
                f"{Fore.RED}ALERT: Deviation/Pinned Value DETECTED \n"
                f"Target ID: {hex(arb_id)} \n"
                f"Value Stuck at: {val} for {self.stuck_counters[arb_id]} frames\n"
                f"{Style.RESET_ALL}"
            )
            export_alert("DEVIATION_STUCK", msg, {"stuck_value": val, "frames": self.stuck_counters[arb_id]})
            return False
            
        return True


def detect_node():
    
    with open(valid_id_file) as f:
        data = json.load(f)

    valid_nodes = {int(i['id'], 16): i for i in data}

    pipeline = [
        IDCheck(valid_nodes),
        AllotedLimits(valid_nodes),
        DeviationCheck(valid_nodes),
        TimeCheck(valid_nodes)
    ]

    print("Detection system begin:\n\n")

    try:
        for msg in bus:
            message_safe = True

            for rule in pipeline:
                if not rule.check(msg):
                    message_safe = False
                    break
            
            if message_safe and verbose_level:
                val = int.from_bytes(msg.data[0:1], byteorder='big', signed=True)
                color = SENSOR_COLORS.get(msg.arbitration_id, Fore.GREEN)
                print(
                    f"{color}NOMINAL: \nAuthorized Node Allowed, \n" 
                    f"ID: {hex(msg.arbitration_id)}, \n"
                    f"Data: {val} {Style.RESET_ALL}\n"
                    )

    except KeyboardInterrupt:
        print("Keyboard interrupt, Stopping detection system.")

if __name__ == "__main__":
    detect_node()