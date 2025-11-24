#!/usr/bin/env python3
"""
STM32 MPU6050 Data Logger
Reads serial data and saves to CSV file with timestamps
"""

import serial
import serial.tools.list_ports
import csv
import datetime
import sys
import time

# Configuration
SERIAL_PORT = 'COM9'  # Change to your port (COM3, COM4 on Windows, /dev/ttyUSB0 on Linux)
BAUD_RATE = 115200
CSV_FILENAME = f"gesture_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

# CSV Header
CSV_HEADER = ['timestamp_ms', 'accel_x', 'accel_y', 'accel_z', 
              'gyro_x', 'gyro_y', 'gyro_z', 'label']

def main():
    print("=" * 60)
    print("STM32 MPU6050 Data Logger")
    print("=" * 60)
    print(f"Serial Port: {SERIAL_PORT}")
    print(f"Baud Rate: {BAUD_RATE}")
    print(f"Output File: {CSV_FILENAME}")
    print("=" * 60)
    print("\nPress Ctrl+C to stop logging\n")
    
    try:
        # Open serial port
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)  # Wait for connection to stabilize
        print(f"✅ Connected to {SERIAL_PORT}\n")
        
        # Open CSV file
        with open(CSV_FILENAME, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(CSV_HEADER)
            
            sample_count = 0
            recording_samples = 0
            
            print("Waiting for data...\n")
            
            while True:
                try:
                    # Read line from serial
                    line = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    if not line:
                        continue
                    
                    # Print all lines for debugging
                    print(line)
                    
                    # Check if it's CSV data (starts with digit)
                    if line and line[0].isdigit():
                        # Parse CSV line
                        data = line.split(',')
                        
                        # Validate format (should have 8 fields)
                        if len(data) == 8:
                            writer.writerow(data)
                            csvfile.flush()  # Force write to disk
                            sample_count += 1
                            recording_samples += 1
                            
                            # Show progress every 10 samples
                            if sample_count % 10 == 0:
                                print(f"💾 Saved {sample_count} samples (Recording: {data[7]})")
                    
                    # Detect when recording stops
                    elif "Stopped" in line or "Idle" in line:
                        if recording_samples > 0:
                            print(f"\n📊 Recorded {recording_samples} samples\n")
                            recording_samples = 0
                
                except UnicodeDecodeError:
                    # Skip lines with encoding errors
                    continue
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    print(f"⚠️ Error parsing line: {e}")
                    continue
    
    except serial.SerialException as e:
        print(f"❌ Serial port error: {e}")
        print("\nAvailable ports:")
        ports = serial.tools.list_ports.comports()
        for port in ports:
            print(f"  - {port.device}: {port.description}")
        sys.exit(1)
    
    except KeyboardInterrupt:
        print(f"\n\n✅ Logging stopped. Total samples: {sample_count}")
        print(f"📁 Data saved to: {CSV_FILENAME}")
    
    finally:
        if 'ser' in locals() and ser.is_open:
            ser.close()

if __name__ == "__main__":
    main()