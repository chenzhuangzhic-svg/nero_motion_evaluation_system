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
df = df.dropna(subset=['time_sec', 'x', 'y', 'z'])

time = df['time_sec'] - df['time_sec'].iloc[0]

dt = df['time_sec'].diff()
dx = df['x'].diff()
dy = df['y'].diff()
dz = df['z'].diff()

ds = (dx**2 + dy**2 + dz**2) ** 0.5
speed = ds / dt

# 去掉第一行空值，以及 dt <= 0 的异常点
valid = speed.notna() & (dt > 0)
speed_valid = speed[valid]
time_valid = time[valid]

max_speed = speed_valid.max()
mean_speed = speed_valid.mean()
std_speed = speed_valid.std()
duration = time.iloc[-1] - time.iloc[0]
point_count = len(df)

if mean_speed != 0:
    cv_speed = std_speed / mean_speed
else:
    cv_speed = 0

print('===== End-Effector Speed Analysis Result =====')
print(f'CSV file: {csv_path}')
print(f'Point count: {point_count}')
print(f'Duration: {duration:.4f} s')
print(f'Max speed: {max_speed:.6f} m/s')
print(f'Mean speed: {mean_speed:.6f} m/s')
print(f'Speed standard deviation: {std_speed:.6f} m/s')
print(f'Speed fluctuation coefficient: {cv_speed:.6f}')

# 保存统计结果
result_path = os.path.expanduser('~/nero_speed_analysis_result.csv')
result_df = pd.DataFrame([{
    'csv_file': csv_path,
    'point_count': point_count,
    'duration_s': duration,
    'max_speed_m_s': max_speed,
    'mean_speed_m_s': mean_speed,
    'std_speed_m_s': std_speed,
    'speed_fluctuation_coefficient': cv_speed
}])
result_df.to_csv(result_path, index=False)
print(f'Result saved to: {result_path}')

# 绘图
plt.figure()
plt.plot(time_valid, speed_valid, label='linear speed')
plt.axhline(mean_speed, linestyle='--', label='mean speed')
plt.xlabel('Time / s')
plt.ylabel('End-effector linear speed / m/s')
plt.title('NERO End-Effector Linear Speed Analysis')
plt.grid(True)
plt.legend()
plt.show()
