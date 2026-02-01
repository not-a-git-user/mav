import can
import time
import random
import sys
import threading
from colorama import Fore, Style, init

try:
    init()
    bus = can.interface.Bus(interface='socketcan', channel='vcan0')
except OSError:
    print("Can't bind to vcan0 interface")
    sys.exit(1)

SENSOR_COLORS = {
    0x100: Fore.MAGENTA,
    0x200: Fore.WHITE,
    0x300: Fore.BLUE
}

def sensors(id, interval, limits):
    min_l = limits[0]
    max_l = limits[1]

    color = SENSOR_COLORS.get(id, Fore.WHITE)
    while True:
        safe_value = random.randint(min_l, max_l)
        data_bytes = safe_value.to_bytes(1, byteorder='big', signed=True)
        full_data = list(data_bytes) + [0] * 7

        msg = can.Message(
            arbitration_id=id,
            data=full_data,
            is_extended_id=False
        )

        bus.send(msg)
        print(
            f"{color}ID = {hex(msg.arbitration_id)}\n"
            f"Data = {safe_value}\n"
            f"Interval = {interval}{Style.RESET_ALL}\n"
            )
        time.sleep(interval)

def send_sensors():
    
    print("Authorized nodes sending data...")
    import json
    with open("valid_ids.json") as f:
        valid_ids = json.load(f)

    try:
        for i in valid_ids:
            node_id = int(i['id'], 16) 
            threading.Thread(
                target=sensors, 
                args=(node_id, i['interval'], i['limits']),
                daemon=True).start()
                
        while True:
            time.sleep(1)

            
    except KeyboardInterrupt:
        print("\nStopping sensors.")

if __name__ == "__main__":
    send_sensors()