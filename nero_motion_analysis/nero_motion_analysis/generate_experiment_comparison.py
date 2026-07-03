import os

import pandas as pd
import matplotlib.pyplot as plt


def get_results_dir():
    return os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/results')


def load_experiment_index(results_dir):
    index_path = os.path.join(results_dir, 'experiment_index.csv')

    if not os.path.exists(index_path):
        raise FileNotFoundError(
            'experiment_index.csv not found. '
            'Please run: ros2 run nero_motion_analysis generate_experiment_index'
        )

    df = pd.read_csv(index_path)

    if len(df) == 0:
        raise ValueError('experiment_index.csv is empty.')

    df['experiment_no'] = range(1, len(df) + 1)

    return df


def save_single_metric_plot(df, metric, ylabel, title, save_path):
    if metric not in df.columns:
        print(f'[SKIP] Metric not found: {metric}')
        return False

    data = pd.to_numeric(df[metric], errors='coerce')

    if data.dropna().empty:
        print(f'[SKIP] Metric has no valid data: {metric}')
        return False

    plt.figure()
    plt.plot(df['experiment_no'], data, marker='o')
    plt.xlabel('Experiment No.')
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True)
    plt.xticks(df['experiment_no'])
    plt.savefig(save_path, dpi=300)
    plt.close()

    print(f'Saved: {save_path}')
    return True


def save_workspace_span_plot(df, save_path):
    required = ['x_span_m', 'y_span_m', 'z_span_m']

    for col in required:
        if col not in df.columns:
            print('[SKIP] Workspace span columns not complete.')
            return False

    x = df['experiment_no']
    x_span = pd.to_numeric(df['x_span_m'], errors='coerce')
    y_span = pd.to_numeric(df['y_span_m'], errors='coerce')
    z_span = pd.to_numeric(df['z_span_m'], errors='coerce')

    if x_span.dropna().empty and y_span.dropna().empty and z_span.dropna().empty:
        print('[SKIP] Workspace span has no valid data.')
        return False

    plt.figure()
    plt.plot(x, x_span, marker='o', label='X span')
    plt.plot(x, y_span, marker='o', label='Y span')
    plt.plot(x, z_span, marker='o', label='Z span')
    plt.xlabel('Experiment No.')
    plt.ylabel('Workspace span / m')
    plt.title('Workspace Span Comparison')
    plt.grid(True)
    plt.legend()
    plt.xticks(x)
    plt.savefig(save_path, dpi=300)
    plt.close()

    print(f'Saved: {save_path}')
    return True


def generate_html(df, chart_files, html_path):
    html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>NERO 多次实验对比分析</title>
    <style>
        body {
            font-family: Arial, "Microsoft YaHei", sans-serif;
            margin: 36px;
            color: #222;
        }
        h1 {
            text-align: center;
            border-bottom: 2px solid #333;
            padding-bottom: 12px;
        }
        h2 {
            margin-top: 32px;
            border-left: 6px solid #444;
            padding-left: 10px;
        }
        img {
            max-width: 90%;
            display: block;
            margin: 16px auto;
            border: 1px solid #ccc;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            font-size: 14px;
            margin-top: 12px;
        }
        th, td {
            border: 1px solid #999;
            padding: 6px 8px;
            text-align: left;
        }
        th {
            background-color: #eee;
        }
        .note {
            background-color: #f7f7f7;
            border-left: 4px solid #888;
            padding: 12px;
            margin: 16px 0;
        }
    </style>
</head>
<body>
<h1>NERO 运动性能评估多次实验对比分析</h1>

<div class="note">
本报告基于 experiment_index.csv 自动生成，用于观察多次实验之间的速度、角速度和工作空间指标变化。
当前阶段主要用于仿真流程验证和实验数据管理，暂不代表真实机械臂实物性能。
</div>
"""

    html += f'<h2>1. 实验数量</h2>\n<p>共汇总 {len(df)} 次实验。</p>\n'

    html += '<h2>2. 对比图</h2>\n'

    for title, file_name in chart_files:
        html += f'<h3>{title}</h3>\n'
        html += f'<img src="{file_name}" alt="{file_name}">\n'

    html += '<h2>3. 实验简表</h2>\n'

    columns = [
        'experiment_no',
        'test_name',
        'data_source',
        'duration_s',
        'point_count',
        'max_speed_m_s',
        'mean_speed_m_s',
        'max_angular_speed_rad_s',
        'mean_angular_speed_rad_s',
        'x_span_m',
        'y_span_m',
        'z_span_m'
    ]

    valid_columns = [col for col in columns if col in df.columns]

    html += '<table>\n<tr>\n'
    for col in valid_columns:
        html += f'<th>{col}</th>\n'
    html += '</tr>\n'

    for _, row in df.iterrows():
        html += '<tr>\n'
        for col in valid_columns:
            value = row[col]
            try:
                if isinstance(value, float):
                    value = f'{value:.6f}'
            except Exception:
                pass
            html += f'<td>{value}</td>\n'
        html += '</tr>\n'

    html += """
</table>
</body>
</html>
"""

    with open(html_path, 'w') as f:
        f.write(html)

    print(f'Saved: {html_path}')


def main():
    results_dir = get_results_dir()
    df = load_experiment_index(results_dir)

    comparison_dir = os.path.join(results_dir, 'experiment_comparison')
    os.makedirs(comparison_dir, exist_ok=True)

    chart_files = []

    plots = [
        (
            'max_speed_m_s',
            'Max linear speed / m/s',
            'Max End-Effector Linear Speed Comparison',
            'max_linear_speed_comparison.png',
            '最大末端线速度对比'
        ),
        (
            'mean_speed_m_s',
            'Mean linear speed / m/s',
            'Mean End-Effector Linear Speed Comparison',
            'mean_linear_speed_comparison.png',
            '平均末端线速度对比'
        ),
        (
            'max_angular_speed_rad_s',
            'Max angular speed / rad/s',
            'Max End-Effector Angular Speed Comparison',
            'max_angular_speed_comparison.png',
            '最大末端角速度对比'
        ),
        (
            'mean_angular_speed_rad_s',
            'Mean angular speed / rad/s',
            'Mean End-Effector Angular Speed Comparison',
            'mean_angular_speed_comparison.png',
            '平均末端角速度对比'
        ),
    ]

    for metric, ylabel, title, file_name, cn_title in plots:
        save_path = os.path.join(comparison_dir, file_name)
        ok = save_single_metric_plot(df, metric, ylabel, title, save_path)
        if ok:
            chart_files.append((cn_title, file_name))

    workspace_file = 'workspace_span_comparison.png'
    workspace_path = os.path.join(comparison_dir, workspace_file)
    ok = save_workspace_span_plot(df, workspace_path)
    if ok:
        chart_files.append(('工作空间跨度对比', workspace_file))

    html_path = os.path.join(comparison_dir, 'experiment_comparison.html')
    generate_html(df, chart_files, html_path)

    print('Experiment comparison generated.')
    print(f'Comparison folder: {comparison_dir}')
    print(f'HTML report: {html_path}')


if __name__ == '__main__':
    main()
