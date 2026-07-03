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

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

ax.scatter(df['x'], df['y'], df['z'], s=5)

ax.set_xlabel('X / m')
ax.set_ylabel('Y / m')
ax.set_zlabel('Z / m')
ax.set_title('NERO End-Effector Workspace Points')

plt.show()

print('X range:', df['x'].min(), '~', df['x'].max())
print('Y range:', df['y'].min(), '~', df['y'].max())
print('Z range:', df['z'].min(), '~', df['z'].max())
print('Total points:', len(df))
