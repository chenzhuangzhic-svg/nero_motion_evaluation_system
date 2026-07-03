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
df = df.dropna(subset=['x', 'y', 'z'])

x_min, x_max = df['x'].min(), df['x'].max()
y_min, y_max = df['y'].min(), df['y'].max()
z_min, z_max = df['z'].min(), df['z'].max()

x_range = x_max - x_min
y_range = y_max - y_min
z_range = z_max - z_min

r = (df['x']**2 + df['y']**2 + df['z']**2) ** 0.5

print('===== Workspace Analysis Result =====')
print(f'Point count: {len(df)}')
print(f'X range: {x_min:.4f} ~ {x_max:.4f} m, span = {x_range:.4f} m')
print(f'Y range: {y_min:.4f} ~ {y_max:.4f} m, span = {y_range:.4f} m')
print(f'Z range: {z_min:.4f} ~ {z_max:.4f} m, span = {z_range:.4f} m')
print(f'Max distance from base_link: {r.max():.4f} m')
print(f'Mean distance from base_link: {r.mean():.4f} m')

# 三维点云
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.scatter(df['x'], df['y'], df['z'], s=5)
ax.set_xlabel('X / m')
ax.set_ylabel('Y / m')
ax.set_zlabel('Z / m')
ax.set_title('NERO End-Effector Workspace Point Cloud')
plt.show()
