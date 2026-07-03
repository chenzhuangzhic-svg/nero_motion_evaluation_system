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

# XY projection
plt.figure()
plt.scatter(df['x'], df['y'], s=8)
plt.xlabel('X / m')
plt.ylabel('Y / m')
plt.title('NERO Workspace Projection: XY Plane')
plt.grid(True)
plt.axis('equal')

# XZ projection
plt.figure()
plt.scatter(df['x'], df['z'], s=8)
plt.xlabel('X / m')
plt.ylabel('Z / m')
plt.title('NERO Workspace Projection: XZ Plane')
plt.grid(True)
plt.axis('equal')

# YZ projection
plt.figure()
plt.scatter(df['y'], df['z'], s=8)
plt.xlabel('Y / m')
plt.ylabel('Z / m')
plt.title('NERO Workspace Projection: YZ Plane')
plt.grid(True)
plt.axis('equal')

plt.show()
