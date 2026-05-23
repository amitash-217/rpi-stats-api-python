from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import vcgencmd
import subprocess
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],            # Allows these origins
    allow_credentials=True,           # Allows cookies/auth headers
    allow_methods=["*"],              # Allows all HTTP methods
    allow_headers=["*"],              # Allows all headers
)

# Define a response model
class StatsResponse(BaseModel):
    temp: float
    volts: float
    load_avg_1m: float
    load_avg_5m: float
    load_avg_15m: float
    memory: float

def get_load_avg():
    result = subprocess.run(['top', '-b', '-n1'], stdout=subprocess.PIPE, text=True)
    first_line = result.stdout.splitlines()[0]
    match = re.search(r'load average: ([0-9.]+), ([0-9.]+), ([0-9.]+)', first_line)

    if match:
        load_1, load_5, load_15 = match.groups()
        return {"load_avg_1m": load_1, "load_avg_5m": load_5, "load_avg_15m": load_15}
    else:
        return {"load_avg_1m": 0, "load_avg_5m": 0, "load_avg_15m": 0}
    
def get_memory():
    result = subprocess.run(['free', '-h'], stdout=subprocess.PIPE, text=True)

    for line in result.stdout.splitlines():
        if line.startswith('Mem:'):
            parts = line.split()
            used = parts[2]
            usedFloat = parse_memory_to_gb(used)
            return {"memory": usedFloat}
        
def parse_memory_to_gb(mem_str):
    """
    Converts memory strings like '3.1Gi', '512Mi' into GB as float.
    """
    units = {'k': 1/1024/1024, 'm': 1/1024, 'g': 1, 't': 1024}
    match = re.match(r"([\d.]+)([kKmMgGtT]i?)", mem_str)
    if match:
        value, unit = match.groups()
        unit = unit.lower().replace('i', '')  # Normalize 'Gi' → 'g'
        return float(value) * units[unit]
    else:
        raise ValueError(f"Could not parse memory string: {mem_str}")

@app.get("/stats", response_model=StatsResponse)
def get_temp():
    temp = vcgencmd.measure_temp()
    voltage = vcgencmd.measure_volts('core')
    payload = {"temp": temp, "volts": voltage}
    return get_load_avg() | payload | get_memory()
