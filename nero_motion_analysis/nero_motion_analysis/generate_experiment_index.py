import glob
import json
import os

import pandas as pd


def read_json_if_exists(path):
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def find_report_dirs():
    results_dir = os.path.expanduser('~/ros2_ws/src/nero_motion_analysis/results')

    report_dirs = [
        d for d in glob.glob(os.path.join(results_dir, 'report_*'))
        if os.path.isdir(d)
    ]

    report_dirs = sorted(report_dirs, key=os.path.getmtime)

    return results_dir, report_dirs


def collect_one_report(report_dir):
    summary_path = os.path.join(report_dir, 'motion_analysis_summary.csv')
    metadata_path = os.path.join(report_dir, 'source_metadata.json')
    report_info_path = os.path.join(report_dir, 'report_info.json')
    html_path = os.path.join(report_dir, 'report.html')

    if not os.path.exists(summary_path):
        return None

    try:
        summary = pd.read_csv(summary_path).iloc[0].to_dict()
    except Exception:
        return None

    metadata = read_json_if_exists(metadata_path)
    report_info = read_json_if_exists(report_info_path)

    row = {
        'report_name': os.path.basename(report_dir),
        'test_name': metadata.get('test_name', 'unknown'),
        'test_type': metadata.get('test_type', 'unknown'),
        'data_source': metadata.get('data_source', 'unknown'),
        'base_frame': metadata.get('base_frame', 'unknown'),
        'ee_frame': metadata.get('ee_frame', 'unknown'),
        'sample_period_s': metadata.get('sample_period', 'unknown'),
        'source_csv': report_info.get('source_csv', 'unknown'),
        'report_html': html_path if os.path.exists(html_path) else '',
        'report_dir': report_dir,
    }

    for key, value in summary.items():
        row[key] = value

    return row


def generate_html_index(df, html_path):
    html = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>NERO 实验报告总表</title>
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
        table {
            border-collapse: collapse;
            width: 100%;
            font-size: 14px;
        }
        th, td {
            border: 1px solid #999;
            padding: 6px 8px;
            text-align: left;
        }
        th {
            background-color: #eee;
        }
        tr:nth-child(even) {
            background-color: #f8f8f8;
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
<h1>NERO 运动性能评估实验总表</h1>

<div class="note">
本页面自动汇总 results 文件夹下的所有 report_ 开头实验报告，用于实验记录、结果追溯和多次实验对比。
</div>

<table>
<tr>
"""

    columns_to_show = [
        'report_name',
        'test_name',
        'test_type',
        'data_source',
        'duration_s',
        'point_count',
        'max_speed_m_s',
        'mean_speed_m_s',
        'max_angular_speed_rad_s',
        'mean_angular_speed_rad_s',
        'x_span_m',
        'y_span_m',
        'z_span_m',
        'report_html'
    ]

    valid_columns = [col for col in columns_to_show if col in df.columns]

    for col in valid_columns:
        html += f'<th>{col}</th>\n'

    html += '</tr>\n'

    for _, row in df.iterrows():
        html += '<tr>\n'
        for col in valid_columns:
            value = row.get(col, '')

            if col == 'report_html' and isinstance(value, str) and value:
                value = f'<a href="{value}">打开报告</a>'
            else:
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


def main():
    results_dir, report_dirs = find_report_dirs()

    if not report_dirs:
        print('No report folder found.')
        return

    rows = []

    for report_dir in report_dirs:
        row = collect_one_report(report_dir)
        if row is not None:
            rows.append(row)

    if not rows:
        print('No valid report summary found.')
        return

    df = pd.DataFrame(rows)

    csv_path = os.path.join(results_dir, 'experiment_index.csv')
    html_path = os.path.join(results_dir, 'experiment_index.html')

    df.to_csv(csv_path, index=False)
    generate_html_index(df, html_path)

    print('Experiment index generated.')
    print(f'CSV index: {csv_path}')
    print(f'HTML index: {html_path}')
    print(f'Total reports: {len(df)}')


if __name__ == '__main__':
    main()
