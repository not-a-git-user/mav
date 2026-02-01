import ipaddress
import socket
import struct
import sys
import argparse
import time
from config import get_gemini_client
# from config import get_ai_client

client = get_gemini_client()
# client = get_ai_client()
last_ai_call = 0

# [BUG FIX] Removed broken/unused Queue class
# class Queue: ...

parser = argparse.ArgumentParser(description="Network packet sniffer")
group = parser.add_mutually_exclusive_group(required=True)
group.add_argument('--ip', help="IP address to sniff on")
group.add_argument('--all', help="Sniff on all interfaces", action="store_true")
parser.add_argument('--proto', help = "Protocol to sniff (tcp, udp, icmp, all)", default='all', required=False)
parser.add_argument('--port', help="Filter by port number", type=int)
parser.add_argument('--output', help="Save output to a file")
parser.add_argument('--data', help="Display data", action="store_true")
parser.add_argument('--analysis', help="Display's an ai overview of each packet", action="store_true")
opts = parser.parse_args()

class Packet:
    def __init__(self,data):
        self.packet = data
        # [BUG FIX] Changed '<' (Little Endian) to '!' (Big Endian/Network) for correct IP header parsing
        header = struct.unpack('!BBHHHBBH4s4s',self.packet[0:20])
        self.ver = header[0] >> 4
        self.ihl = header[0] & 0xF
        self.tos = header[1]
        self.len = header[2]
        self.id = header[3]
        self.off = header[4]
        self.ttl = header[5]
        self.pro = header[6]
        self.num = header[7]
        self.src = header[8]
        self.dest = header[9]

        self.src_addr = ipaddress.ip_address(self.src)
        self.dest_addr = ipaddress.ip_address(self.dest)

        self.protocol_map = {1: "ICMP", 6: "TCP", 17: "UDP"}

        self.window_size = None
        self.src_port = None
        self.dest_port = None
        ip_header_length = self.ihl * 4

        if self.pro == 6: # TCP
           tcp_header = struct.unpack('!HHIIBBHHH',self.packet[ip_header_length:ip_header_length+20])
           self.src_port = tcp_header[0]
           self.dest_port = tcp_header[1]
           self.window_size = tcp_header[6]
        elif self.pro == 17: # UDP
            udp_header = struct.unpack('!HHHH', self.packet[ip_header_length:ip_header_length+8])
            self.src_port = udp_header[0]
            self.dest_port = udp_header[1]

        try:
            self.protocol = self.protocol_map[self.pro]
        except Exception as e:
            print(f'{e} No protocol for {self.pro}')
            self.protocol = str(self.pro)
    
    def guess_os(self):
        if self.ttl<=64:
            if self.window_size == 5840 or self.window_size == 29200:
                return "Linux"
            return "Linux/Android/iOS"
        elif self.ttl<=128:
            if self.window_size == 8192 or self.window_size == 65535:
                return "Windows"
            return "Windows"
        elif self.ttl <= 255:
            return "Solaris/Cisco"
        return "Unknown OS"

    def print_header_short(self):
        os_label = f"({self.guess_os()})" if self.pro == 6 else " "
        port_info = ""
        if self.src_port and self.dest_port:
            port_info = f" | {self.src_port} -> {self.dest_port}"
        print(f'Protocol: {self.protocol} | OS Label: {os_label} | Path: {self.src_addr} -> {self.dest_addr}{port_info}')
    def print_data(self):
        ip_header_length = self.ihl * 4
        data = self.packet[ip_header_length:]
        has_actual_text = any(32 <= b <= 126 for b in data)
    
        if has_actual_text:
            # print('\n' + '-'*10 + "ASCII START" + '-'*10 + '\n')
            print("\n" + "-"*20 + "\n")
            for b in data:
                if 32<=b<=126:
                    print(chr(b), end='')
                else:
                    print('.',end='')
            print("\n" + "-"*20 + "\n")
#---------------------------------------------------------------------------------------------------------  
#For a gemini Model
def packet_analyzer(payload):
    global last_ai_call
    # if not client or (time.time() - last_ai_call < 20):
    #     return None 
    #Self notes, chr(b) converts a byte value into its ascii, 32-126 is the printable ascii range for small letters, capital letters and special characters, and if there's anything beyond the range, it may cause the code to fail so its replaced using a .
    
    # [BUG FIX] Use the actual payload passed to the function, not the broken Queue
    ascii_packet = "".join(chr(b) if 32 <= b <= 126 else "." for b in payload[:300])
    
    hex_sample = payload[:100].hex()
    prompt = (f"Act as a network analyst. Analyze the packet captured."
    f"RAW HEX: {hex_sample}\n"
    f"ASCII STRING: {ascii_packet}\n\n"
    "The prompt is going to be in simple english, perform a basic analysis in not more than 200 characters. Highlight on the command's purpose and risk."
    )

    try:
        last_ai_call = time.time()
        response = client.models.generate_content(
            model= "gemini-1.5-flash", # [BUG FIX] Changed to a valid model version
            contents = prompt
        )
        return response.text
    except Exception as e:
        return f"AI error: {e}"
#--------------------------------------------------------------------------------------------------------- 
# ... (Nvidia commented code left as is)

def sniff(host):
    output_file = None
    original_stdout = sys.stdout
    if opts.output:
        output_file = open(opts.output, 'w')
        sys.stdout = output_file

    is_promiscuous = (host == '0.0.0.0')

    try:
        if is_promiscuous:
            sniffer = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
            print("Sniffing on all interfaces in promiscuous mode.")
        else:
            proto = opts.proto.lower()
            if proto == 'tcp':
                socket_protocol = socket.IPPROTO_TCP
            elif proto == 'udp':
                socket_protocol = socket.IPPROTO_UDP
            elif proto == 'icmp':
                socket_protocol = socket.IPPROTO_ICMP
            else: # all
                socket_protocol = socket.IPPROTO_RAW
            
            sniffer = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket_protocol)
            sniffer.bind((host, 0))
            sniffer.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
            print(f"Bound to host: {host}")

        i = 1
        while True:
            raw_data, addr = sniffer.recvfrom(65535)

            ip_packet_data = raw_data
            if is_promiscuous:
                # For AF_PACKET, we get the full ethernet frame.
                # Unpack ethernet header (14 bytes) to check protocol
                if len(raw_data) < 14:
                    continue
                eth_header = struct.unpack('!6s6sH', raw_data[:14])
                
                # [BUG FIX] Removed socket.ntohs(). eth_header[2] is already 0x0800 thanks to '!H' unpack.
                # ntohs would flip it to 8 on LE systems, causing the check to fail.
                ethertype = eth_header[2]
                
                if ethertype != 0x0800: # Skip non-IPv4 packets
                    continue
                
                ip_packet_data = raw_data[14:]

            packet = Packet(ip_packet_data)
            
            # Protocol filtering
            proto_opt = opts.proto.lower()
            if proto_opt != 'all':
                if proto_opt == 'tcp' and packet.pro != 6: continue
                if proto_opt == 'udp' and packet.pro != 17: continue
                if proto_opt == 'icmp' and packet.pro != 1: continue

            # Port filtering
            if opts.port and opts.port not in (packet.src_port, packet.dest_port):
                continue

            # [BUG FIX] Removed PQueue.enqueue(packet) - queue logic was broken/unused
            
            packet.print_header_short()
            
            ip_header_length = packet.ihl * 4
            payload = ip_packet_data[ip_header_length:]
            
            print(f"\nPacket {i}: \n")
            i = i + 1
            if opts.data:
                packet.print_data()
            if opts.analysis:
                result = packet_analyzer(payload)
                if result and i%2!=0:
                    print(f"\nAI analysis: {result}\n")

    except PermissionError:
        print("\nError: Must be run as root to use raw sockets.", file=sys.__stderr__)
        sys.exit(1)
    except KeyboardInterrupt:
        print(f"\nConnection terminated.")
        sys.exit(1)
    finally:
        if output_file:
            output_file.close()
            sys.stdout = original_stdout


  
if __name__ == '__main__':
    if opts.all:
        host_to_sniff = '0.0.0.0'
    else:
        host_to_sniff = opts.ip
    sniff(host_to_sniff)

