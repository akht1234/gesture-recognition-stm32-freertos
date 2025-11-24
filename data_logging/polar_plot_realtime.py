#!/usr/bin/env python3
"""
Real-Time 6-Axis Gesture Visualization
Shows all 6 axes (accel_x/y/z + gyro_x/y/z) updating live
"""

import serial
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from collections import deque
from mpl_toolkits.mplot3d import Axes3D
import sys

# Configuration
SERIAL_PORT = 'COM9'  # Change to your port
BAUD_RATE = 115200
MAX_POINTS = 100  # Number of points to display

# Data buffers for all 6 axes
accel_x = deque(maxlen=MAX_POINTS)
accel_y = deque(maxlen=MAX_POINTS)
accel_z = deque(maxlen=MAX_POINTS)
gyro_x = deque(maxlen=MAX_POINTS)
gyro_y = deque(maxlen=MAX_POINTS)
gyro_z = deque(maxlen=MAX_POINTS)
timestamps = deque(maxlen=MAX_POINTS)

current_label = "none"
recording = False
is_idle = True

# Create figure with 6 subplots
fig = plt.figure(figsize=(18, 10))
fig.suptitle('Real-Time 6-Axis Gesture Visualization', 
             fontsize=16, fontweight='bold')

# ============================================================================
# POLAR PLOTS (Top Row)
# ============================================================================

# Gyro XY Polar (rotation in horizontal plane)
ax1 = fig.add_subplot(231, projection='polar')
line1, = ax1.plot([], [], 'b-', linewidth=2.5, alpha=0.7, label='Gyro XY')
scatter1 = ax1.scatter([], [], c='red', s=200, alpha=1.0, zorder=5, marker='o', edgecolors='white', linewidths=3)
ax1.set_ylim(0, 100)
ax1.set_title('Gyro XY (Horizontal Rotation)', fontsize=12, fontweight='bold', pad=10)
ax1.grid(True, alpha=0.3, linewidth=0.5)

# Gyro XZ Polar (rotation in side plane)
ax2 = fig.add_subplot(232, projection='polar')
line2, = ax2.plot([], [], 'g-', linewidth=2.5, alpha=0.7, label='Gyro XZ')
scatter2 = ax2.scatter([], [], c='red', s=200, alpha=1.0, zorder=5, marker='o', edgecolors='white', linewidths=3)
ax2.set_ylim(0, 100)
ax2.set_title('Gyro XZ (Pitch Rotation)', fontsize=12, fontweight='bold', pad=10)
ax2.grid(True, alpha=0.3, linewidth=0.5)

# Accel XY Polar (movement in horizontal plane)
ax3 = fig.add_subplot(233, projection='polar')
line3, = ax3.plot([], [], 'm-', linewidth=2.5, alpha=0.7, label='Accel XY')
scatter3 = ax3.scatter([], [], c='red', s=200, alpha=1.0, zorder=5, marker='o', edgecolors='white', linewidths=3)
ax3.set_ylim(0, 2)
ax3.set_title('Accel XY (Horizontal Movement)', fontsize=12, fontweight='bold', pad=10)
ax3.grid(True, alpha=0.3, linewidth=0.5)

# ============================================================================
# 3D PLOTS (Middle Row)
# ============================================================================

# 3D Accelerometer trajectory
ax4 = fig.add_subplot(234, projection='3d')
line4, = ax4.plot([], [], [], 'r-', linewidth=2.5, alpha=0.7)
point4, = ax4.plot([], [], [], 'ro', markersize=14, markeredgecolor='white', markeredgewidth=2.5)
ax4.set_xlim(-2, 2)
ax4.set_ylim(-2, 2)
ax4.set_zlim(-2, 2)
ax4.set_xlabel('X (g)', fontsize=10, fontweight='bold')
ax4.set_ylabel('Y (g)', fontsize=10, fontweight='bold')
ax4.set_zlabel('Z (g)', fontsize=10, fontweight='bold')
ax4.set_title('3D Accelerometer', fontsize=12, fontweight='bold', pad=10)
ax4.grid(True, alpha=0.3)

# 3D Gyroscope trajectory
ax5 = fig.add_subplot(235, projection='3d')
line5, = ax5.plot([], [], [], 'b-', linewidth=2.5, alpha=0.7)
point5, = ax5.plot([], [], [], 'bo', markersize=14, markeredgecolor='white', markeredgewidth=2.5)
ax5.set_xlim(-100, 100)
ax5.set_ylim(-100, 100)
ax5.set_zlim(-100, 100)
ax5.set_xlabel('X (°/s)', fontsize=10, fontweight='bold')
ax5.set_ylabel('Y (°/s)', fontsize=10, fontweight='bold')
ax5.set_zlabel('Z (°/s)', fontsize=10, fontweight='bold')
ax5.set_title('3D Gyroscope', fontsize=12, fontweight='bold', pad=10)
ax5.grid(True, alpha=0.3)

# Magnitude plot
ax6 = fig.add_subplot(236)
line6a, = ax6.plot([], [], 'r-', linewidth=2.5, alpha=0.8, label='Accel Mag')
line6b, = ax6.plot([], [], 'b-', linewidth=2.5, alpha=0.8, label='Gyro Mag')
ax6.set_xlim(0, MAX_POINTS)
ax6.set_ylim(0, 150)
ax6.set_xlabel('Samples', fontsize=11, fontweight='bold')
ax6.set_ylabel('Magnitude', fontsize=11, fontweight='bold')
ax6.set_title('Sensor Magnitudes', fontsize=12, fontweight='bold', pad=10)
ax6.legend(loc='upper right', fontsize=10)
ax6.grid(True, alpha=0.3, linewidth=0.5)

# Status text
status_text = fig.text(0.5, 0.02, 'Waiting for data...', 
                       ha='center', fontsize=13, fontweight='bold',
                       bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.6))

# Color map for gestures
color_map = {
    'circle': '#2E86DE',    # Blue
    'square': '#10AC84',    # Green
    'triangle': '#EE5A6F',  # Red
    'none': '#95A5A6'       # Gray
}

def clear_buffers():
    """Clear all data buffers"""
    accel_x.clear()
    accel_y.clear()
    accel_z.clear()
    gyro_x.clear()
    gyro_y.clear()
    gyro_z.clear()
    timestamps.clear()

def init():
    """Initialize animation"""
    return (line1, scatter1, line2, scatter2, line3, scatter3,
            line4, point4, line5, point5, line6a, line6b, status_text)

def update(frame):
    """Update all plots with new data"""
    global current_label, recording, is_idle
    
    try:
        if ser.in_waiting:
            line = ser.readline().decode('utf-8', errors='ignore').strip()
            
            # Parse CSV data
            if line and line[0].isdigit():
                data = line.split(',')
                if len(data) == 8:
                    timestamp = int(data[0])
                    ax = float(data[1])
                    ay = float(data[2])
                    az = float(data[3])
                    gx = float(data[4])
                    gy = float(data[5])
                    gz = float(data[6])
                    label = data[7]
                    
                    current_label = label
                    recording = True
                    is_idle = False
                    
                    # Add to buffers
                    accel_x.append(ax)
                    accel_y.append(ay)
                    accel_z.append(az)
                    gyro_x.append(gx)
                    gyro_y.append(gy)
                    gyro_z.append(gz)
                    timestamps.append(timestamp)
                    
                    # Get current color
                    color = color_map.get(label, color_map['none'])
                    
                    if len(accel_x) > 1:
                        # ====================================================
                        # Update Gyro XY Polar
                        # ====================================================
                        angles_gxy = [np.arctan2(gy, gx) for gx, gy in zip(gyro_x, gyro_y)]
                        radii_gxy = [np.sqrt(gx**2 + gy**2) for gx, gy in zip(gyro_x, gyro_y)]
                        line1.set_data(angles_gxy, radii_gxy)
                        line1.set_color(color)
                        if len(angles_gxy) > 0:
                            scatter1.set_offsets(np.c_[angles_gxy[-1:], radii_gxy[-1:]])
                            scatter1.set_color(color)
                        
                        # Update axis limits dynamically
                        if radii_gxy:
                            max_r = max(radii_gxy) * 1.2
                            ax1.set_ylim(0, max(max_r, 10))
                        
                        # ====================================================
                        # Update Gyro XZ Polar
                        # ====================================================
                        angles_gxz = [np.arctan2(gz, gx) for gx, gz in zip(gyro_x, gyro_z)]
                        radii_gxz = [np.sqrt(gx**2 + gz**2) for gx, gz in zip(gyro_x, gyro_z)]
                        line2.set_data(angles_gxz, radii_gxz)
                        line2.set_color(color)
                        if len(angles_gxz) > 0:
                            scatter2.set_offsets(np.c_[angles_gxz[-1:], radii_gxz[-1:]])
                            scatter2.set_color(color)
                        
                        if radii_gxz:
                            max_r = max(radii_gxz) * 1.2
                            ax2.set_ylim(0, max(max_r, 10))
                        
                        # ====================================================
                        # Update Accel XY Polar
                        # ====================================================
                        angles_axy = [np.arctan2(ay, ax) for ax, ay in zip(accel_x, accel_y)]
                        radii_axy = [np.sqrt(ax**2 + ay**2) for ax, ay in zip(accel_x, accel_y)]
                        line3.set_data(angles_axy, radii_axy)
                        line3.set_color(color)
                        if len(angles_axy) > 0:
                            scatter3.set_offsets(np.c_[angles_axy[-1:], radii_axy[-1:]])
                            scatter3.set_color(color)
                        
                        if radii_axy:
                            max_r = max(radii_axy) * 1.2
                            ax3.set_ylim(0, max(max_r, 0.5))
                        
                        # ====================================================
                        # Update 3D Accelerometer
                        # ====================================================
                        line4.set_data_3d(accel_x, accel_y, accel_z)
                        line4.set_color(color)
                        if len(accel_x) > 0:
                            point4.set_data_3d([accel_x[-1]], [accel_y[-1]], [accel_z[-1]])
                            point4.set_color(color)
                        
                        # ====================================================
                        # Update 3D Gyroscope
                        # ====================================================
                        line5.set_data_3d(gyro_x, gyro_y, gyro_z)
                        line5.set_color(color)
                        if len(gyro_x) > 0:
                            point5.set_data_3d([gyro_x[-1]], [gyro_y[-1]], [gyro_z[-1]])
                            point5.set_color(color)
                        
                        # ====================================================
                        # Update Magnitude Plot
                        # ====================================================
                        accel_mags = [np.sqrt(ax**2 + ay**2 + az**2) 
                                     for ax, ay, az in zip(accel_x, accel_y, accel_z)]
                        gyro_mags = [np.sqrt(gx**2 + gy**2 + gz**2) 
                                    for gx, gy, gz in zip(gyro_x, gyro_y, gyro_z)]
                        
                        x_range = list(range(len(accel_mags)))
                        line6a.set_data(x_range, accel_mags)
                        line6b.set_data(x_range, gyro_mags)
                        
                        if accel_mags and gyro_mags:
                            ax6.set_ylim(0, max(max(accel_mags), max(gyro_mags)) * 1.2)
                    
                    # Update status
                    status_text.set_text(
                        f'Recording: {label.upper()} | '
                        f'Samples: {len(accel_x)} | '
                        f'Accel: {np.sqrt(ax**2+ay**2+az**2):.2f}g | '
                        f'Gyro: {np.sqrt(gx**2+gy**2+gz**2):.1f}°/s'
                    )
                    status_text.set_bbox(dict(boxstyle='round', 
                                             facecolor=color, alpha=0.4))
            
            # Handle control messages
            elif 'START:' in line:
                clear_buffers()
                gesture = line.split(':')[1].strip()
                status_text.set_text(f'▶️ STARTED: {gesture}')
                print(f"Started recording: {gesture}")
            
            elif 'STOP:' in line:
                samples = line.split(':')[1].strip()
                status_text.set_text(f'⏹️ STOPPED | {samples}')
                recording = False
                print(f"Stopped: {samples}")
            
            elif 'INFERENCE MODE' in line:
                clear_buffers()
                status_text.set_text('🧠 INFERENCE MODE - Draw gesture')
            
            elif 'COLLECTION MODE' in line:
                clear_buffers()
                status_text.set_text('📊 COLLECTION MODE - Press PA0/PA1')
            
            elif '>>>' in line:
                # Inference result
                status_text.set_text(f'🎯 {line}')
                print(line)
            
            elif '[IDLE]' in line:
                if not is_idle:
                    clear_buffers()
                    is_idle = True
                status_text.set_text('💤 Sensor stationary - waiting for movement')
    
    except Exception as e:
        print(f"Error: {e}")
    
    return (line1, scatter1, line2, scatter2, line3, scatter3,
            line4, point4, line5, point5, line6a, line6b, status_text)

# Open serial port
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    print("="*60)
    print("🚀 Real-Time 6-Axis Gesture Visualization")
    print("="*60)
    print(f"✅ Connected to {SERIAL_PORT} @ {BAUD_RATE} baud")
    print("\nControls:")
    print("  • PA0: Record CIRCLE")
    print("  • PA1: Record SQUARE")
    print("  • PA4: Toggle INFERENCE mode")
    print("\nPlots:")
    print("  • Top Row: Polar plots (Gyro XY, Gyro XZ, Accel XY)")
    print("  • Middle: 3D trajectories (Accel & Gyro)")
    print("  • Bottom: Magnitude over time")
    print("\nColors:")
    print("  🔵 Blue = Circle")
    print("  🟢 Green = Square")
    print("  🔴 Red = Triangle")
    print("\n💡 TIP: Buffers clear automatically when sensor goes idle")
    print("="*60)
except Exception as e:
    print(f"❌ Error opening serial port: {e}")
    sys.exit(1)

# Create animation (10ms update interval)
ani = FuncAnimation(fig, update, init_func=init, interval=10, 
                   blit=False, cache_frame_data=False)

plt.tight_layout(rect=[0, 0.03, 1, 0.98])
plt.show()

# Cleanup
ser.close()
print("\n✅ Visualization closed")