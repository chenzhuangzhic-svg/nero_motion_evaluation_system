import glob
import os

import pandas as pd
import matplotlib.pyplot as plt


def get_latest_csv_files(count=5):
    data_dir = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/data')
    files = glob.glob(os.path.join(data_dir, 'nero_motion_log_*.csv'))

    if len(files) < count:
        raise FileNotFoundError(
            f'Need at least {count} CSV files, but only found {len(files)}.'
        )

    files = sorted(files, key=os.path.getmtime, reverse=True)
    return files[:count]


def get_final_position(csv_path, tail_count=10):
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=['x', 'y', 'z'])

    if len(df) < tail_count:
        tail_df = df
    else:
        tail_df = df.tail(tail_count)

    x = tail_df['x'].mean()
    y = tail_df['y'].mean()
    z = tail_df['z'].mean()

    return x, y, z


def main():
    results_root = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/results')
    os.makedirs(results_root, exist_ok=True)

    report_dir = os.path.join(results_root, 'repeatability_report')
    os.makedirs(report_dir, exist_ok=True)

    csv_files = get_latest_csv_files(count=5)

    records = []

    for index, csv_path in enumerate(csv_files, start=1):
        x, y, z = get_final_position(csv_path)

        records.append({
            'trial': index,
            'csv_file': os.path.basename(csv_path),
            'x': x,
            'y': y,
            'z': z
        })

    df = pd.DataFrame(records)

    x_mean = df['x'].mean()
    y_mean = df['y'].mean()
    z_mean = df['z'].mean()

    df['error_m'] = (
        (df['x'] - x_mean) ** 2
        + (df['y'] - y_mean) ** 2
        + (df['z'] - z_mean) ** 2
    ) ** 0.5

    max_error = df['error_m'].max()
    mean_error = df['error_m'].mean()
    std_error = df['error_m'].std()

    summary = {
        'trial_count': len(df),
        'mean_x_m': x_mean,
        'mean_y_m': y_mean,
        'mean_z_m': z_mean,
        'max_repeatability_error_m': max_error,
        'mean_repeatability_error_m': mean_error,
        'std_repeatability_error_m': std_error
    }

    detail_path = os.path.join(report_dir, 'repeatability_detail.csv')
    summary_path = os.path.join(report_dir, 'repeatability_summary.csv')

    df.to_csv(detail_path, index=False)
    pd.DataFrame([summary]).to_csv(summary_path, index=False)

    print('===== Repeatability Analysis Result =====')
    print(f'Trial count: {len(df)}')
    print(f'Mean position: x={x_mean:.6f}, y={y_mean:.6f}, z={z_mean:.6f} m')
    print(f'Max repeatability error: {max_error:.6f} m')
    print(f'Mean repeatability error: {mean_error:.6f} m')
    print(f'Std repeatability error: {std_error:.6f} m')
    print(f'Detail saved: {detail_path}')
    print(f'Summary saved: {summary_path}')

    fig = plt.figure()
    ax = fig.add_subplot(111, projection='3d')

    ax.scatter(df['x'], df['y'], df['z'], label='trial endpoint')
    ax.scatter([x_mean], [y_mean], [z_mean], marker='x', s=100, label='mean position')

    ax.set_xlabel('X / m')
    ax.set_ylabel('Y / m')
    ax.set_zlabel('Z / m')
    ax.set_title('NERO Repeatability Endpoint Distribution')
    ax.legend()

    fig_path = os.path.join(report_dir, 'repeatability_endpoint_distribution.png')
    plt.savefig(fig_path, dpi=300)
    plt.close()

    print(f'Figure saved: {fig_path}')


if __name__ == '__main__':
    main()
