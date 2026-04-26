import socket
import sys
import os

def receive_n(sock, num_bytes):
    """Read exactly num_bytes from the socket."""
    data = b""
    while len(data) < num_bytes:
        chunk = sock.recv(num_bytes - len(data))
        if not chunk:  # Connection closed or error
            break
        data += chunk
    return data

def main():
    if len(sys.argv) != 4:
        print("Usage: python TupleSpaceClient.py <server-hostname> <server-port> <input-file>")
        sys.exit(1)

    hostname = sys.argv[1]
    port = int(sys.argv[2])
    input_file_path = sys.argv[3]

    if not os.path.exists(input_file_path):
        print(f"Error: Input file '{input_file_path}' does not exist.")
        sys.exit(1)

    with open(input_file_path, 'r') as file:
        lines = file.readlines()

    # TASK 1: Create a TCP/IP socket and connect it to the server.
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((hostname, port))
        print(f"Connected to server at {hostname}:{port}")
    except socket.error as e:
        print(f"Error connecting to server: {e}")
        sys.exit(1)

    try:
        for line in lines:
            line = line.strip()
            if not line:
                continue

            parts = line.split(" ", 2)
            cmd = parts[0]
            message = ""

            # TASK 2: Build the protocol message string to send to the server.
            # Format:  "NNN X key"        for READ / GET
            #          "NNN P key value"   for PUT
            # where NNN is the total message length as a zero-padded 3-digit number,
            # X is "R" for READ and "G" for GET.
            
            if cmd == "READ":
                if len(parts) < 2:
                    print(f"{line}: ERR Invalid READ command")
                    continue
                key = parts[1]
                # Check combined length constraint
                if len(key) > 999:
                    print(f"{line}: ERR Key too long")
                    continue
                # Message format: "NNN R key"
                # The total message includes the 3-digit size header and a space
                msg_body = f"R {key}"
                msg_size = 4 + len(msg_body)  # 3 digits + 1 space + body
                if msg_size > 999:
                    print(f"{line}: ERR Message too long")
                    continue
                message = f"{msg_size:03d} {msg_body}"
                
            elif cmd == "GET":
                if len(parts) < 2:
                    print(f"{line}: ERR Invalid GET command")
                    continue
                key = parts[1]
                # Check combined length constraint
                if len(key) > 999:
                    print(f"{line}: ERR Key too long")
                    continue
                # Message format: "NNN G key"
                msg_body = f"G {key}"
                msg_size = 4 + len(msg_body)  # 3 digits + 1 space + body
                if msg_size > 999:
                    print(f"{line}: ERR Message too long")
                    continue
                message = f"{msg_size:03d} {msg_body}"
                
            elif cmd == "PUT":
                if len(parts) < 3:
                    print(f"{line}: ERR Invalid PUT command")
                    continue
                key = parts[1]
                value = parts[2]
                
                # Validate key length
                if len(key) > 999:
                    print(f"{line}: ERR Key too long")
                    continue
                
                # Validate value length
                if len(value) > 999:
                    print(f"{line}: ERR Value too long")
                    continue
                
                # Check combined length constraint (key + space + value <= 970)
                combined_length = len(key) + 1 + len(value)
                if combined_length > 970:
                    print(f"{line}: ERR Key and value combined length exceeds 970 characters")
                    continue
                
                # Message format: "NNN P key value"
                msg_body = f"P {key} {value}"
                msg_size = 4 + len(msg_body)  # 3 digits + 1 space + body
                if msg_size > 999:
                    print(f"{line}: ERR Message too long")
                    continue
                message = f"{msg_size:03d} {msg_body}"
            else:
                print(f"{line}: ERR Unknown command")
                continue

            # TASK 3: Send the message to the server, then receive the response.
            try:
                # Send the message
                sock.sendall(message.encode())
                
                # Receive response: first read 3 bytes for size
                size_header = receive_n(sock, 3)
                if not size_header or len(size_header) < 3:
                    print(f"{line}: ERR No response from server")
                    continue
                
                try:
                    response_size = int(size_header.decode())
                except ValueError:
                    print(f"{line}: ERR Invalid response format")
                    continue
                
                # Read the remaining bytes (response_size - 3 for the size header)
                remaining_bytes = response_size - 3
                if remaining_bytes > 0:
                    response_body = receive_n(sock, remaining_bytes)
                    if not response_body or len(response_body) < remaining_bytes:
                        print(f"{line}: ERR Incomplete response")
                        continue
                    response = response_body.decode().strip()
                else:
                    response = ""
                    
                print(f"{line}: {response}")
                
            except socket.error as e:
                print(f"{line}: ERR Socket error: {e}")
                break

    except (socket.error, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)
    finally:
        # TASK 4: Close the socket when done
        # finally: is the right place because it ensures the socket is closed
        # even if an error occurs during processing
        sock.close()
        print("Connection closed.")

if __name__ == "__main__":
    main()
