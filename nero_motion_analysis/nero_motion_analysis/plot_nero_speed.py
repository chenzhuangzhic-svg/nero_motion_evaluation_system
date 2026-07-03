import glob
import os

import pandas as pd
import matplotlib.pyplot as plt


files = glob.glob(os.path.expanduser('~/nero_motion_log_*.csv'))
if not files:
    raise FileNotFoundError('No nero_motion_log csv file found.')

csv_path = max(files, key=os.path.getmtime)
print('Using:', csv_path)

df = pd.read_csv(csv_path)

# 去掉可能的空值
df = df.dropna(subset=['time_sec', 'x', 'y', 'z'])

# 计算相邻两点时间差和空间位移
dt = df['time_sec'].diff()
dx = df['x'].diff()
dy = df['y'].diff()
dz = df['z'].diff()

# 末端线速度 v = ds / dt
ds = (dx**2 + dy**2 + dz**2) ** 0.5
speed = ds / dt

# 第一个点没有前一帧，速度为空，去掉
time = df['time_sec'] - df['time_sec'].iloc[0]

plt.figure()
plt.plot(time[1:], speed[1:])
plt.xlabel('Time / s')
plt.ylabel('End-effector linear speed / m/s')
plt.title('NERO End-Effector Linear Speed')
plt.grid(True)
plt.show()

print('Max speed:', speed.max(), 'm/s')
print('Mean speed:', speed.mean(), 'm/s')
