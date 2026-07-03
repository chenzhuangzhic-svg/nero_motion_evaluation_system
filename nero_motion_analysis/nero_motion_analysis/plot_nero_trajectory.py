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

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

ax.plot(df['x'], df['y'], df['z'])
ax.scatter(df['x'].iloc[0], df['y'].iloc[0], df['z'].iloc[0], label='start')
ax.scatter(df['x'].iloc[-1], df['y'].iloc[-1], df['z'].iloc[-1], label='end')

ax.set_xlabel('X / m')
ax.set_ylabel('Y / m')
ax.set_zlabel('Z / m')
ax.set_title('NERO End-Effector Trajectory')
ax.legend()

plt.show()

