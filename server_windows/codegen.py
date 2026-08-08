import os
import sys
import subprocess

def generate_proto_stubs():
    proto_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "proto"))
    output_dir = os.path.dirname(__file__)
    proto_file = os.path.join(proto_dir, "phone_link.proto")

    if not os.path.exists(proto_file):
        raise FileNotFoundError(f"Proto file not found at {proto_file}")

    cmd = [
        sys.executable,
        "-m",
        "grpc_tools.protoc",
        f"-I{proto_dir}",
        f"--python_out={output_dir}",
        f"--grpc_python_out={output_dir}",
        proto_file
    ]

    print(f"[CodeGen] Compiling {proto_file}...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        print("[CodeGen] gRPC Python code generated successfully.")
    else:
        print(f"[CodeGen] Error compiling proto:\n{result.stderr}")

if __name__ == "__main__":
    generate_proto_stubs()
