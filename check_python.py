import sys
import platform

print("Python Version:", sys.version)
print("Python Interpreter:", sys.executable)
print("Operating System:", platform.system())
print("Virtual Environment:", sys.prefix != sys.base_prefix)
