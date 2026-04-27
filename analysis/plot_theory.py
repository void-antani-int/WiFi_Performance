import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

data_points = []

# Parse
df_wifi = pd.read_csv('../theory/final-wifi-fixed.csv', header=None, dtype=str)

# Clean source tag from the first cell if present
df_wifi.iloc[0, 0] = str(df_wifi.iloc[0, 0]).replace('', '') 

for col in range(df_wifi.shape[1]):
    if col + 6 >= df_wifi.shape[1]: continue
    for r in range(df_wifi.shape[0]):
        val = str(df_wifi.iloc[r, col]).strip()
        if 'TCP' in val or 'UDP' in val:
            curve_name = val
            if r + 1 < df_wifi.shape[0]:
                next_val = str(df_wifi.iloc[r+1, col]).strip()
                if next_val in ['MTU', 'Payload']: 
                    for dr in range(r + 2, df_wifi.shape[0]):
                        x_val = df_wifi.iloc[dr, col]
                        y_val = df_wifi.iloc[dr, col + 6]
                        if pd.isna(x_val) or pd.isna(y_val) or 'TCP' in str(x_val) or 'UDP' in str(x_val): break
                        try:
                            x_f = float(str(x_val).replace('.', '').replace(',', '.'))
                            y_f = float(str(y_val).replace('.', '').replace(',', '.'))
                            data_points.append({'Protocol': curve_name, 'Type': 'Wi-Fi', 'X_Value': x_f, 'Bitrate (Mb/s)': y_f})
                        except ValueError:
                            pass

# 2. Parse
df_eth = pd.read_csv('../theory/final-eth.csv', header=None, dtype=str)

# Clean source tag from the first cell if present
df_eth.iloc[0, 0] = str(df_eth.iloc[0, 0]).replace('', '')

for col in range(df_eth.shape[1]):
    if col + 2 >= df_eth.shape[1]: continue 
    for r in range(df_eth.shape[0]):
        val = str(df_eth.iloc[r, col]).strip()
        if 'TCP' in val or 'UDP' in val:
            curve_name = val
            if r + 1 < df_eth.shape[0]:
                next_val = str(df_eth.iloc[r+1, col]).strip()
                if next_val in ['MTU', 'Payload']:
                    for dr in range(r + 2, df_eth.shape[0]):
                        x_val = df_eth.iloc[dr, col]
                        y_val = df_eth.iloc[dr, col + 2]
                        if pd.isna(x_val) or pd.isna(y_val) or 'TCP' in str(x_val) or 'UDP' in str(x_val): break
                        try:
                            x_f = float(str(x_val).replace('.', '').replace(',', '.'))
                            y_f = float(str(y_val).replace('.', '').replace(',', '.'))
                            data_points.append({'Protocol': curve_name, 'Type': 'Ethernet', 'X_Value': x_f, 'Bitrate (Mb/s)': y_f})
                        except ValueError:
                            pass

df_all = pd.DataFrame(data_points)

df_tcp = df_all[df_all['Protocol'].str.contains('TCP')]
df_udp = df_all[df_all['Protocol'].str.contains('UDP')]

def plot_dual_axis(df, title, filename, xlabel):
    fig, ax1 = plt.subplots(figsize=(10, 6))
    
    ax2 = ax1.twinx()

    df_eth = df[df['Type'] == 'Ethernet']
    df_wifi = df[df['Type'] == 'Wi-Fi']

    eth_color = 'darkgray' 
    wifi_palette = sns.color_palette("pastel", n_colors=len(df_wifi['Protocol'].unique()))

    if not df_eth.empty:
        sns.lineplot(data=df_eth, x='X_Value', y='Bitrate (Mb/s)', hue='Protocol',
                     ax=ax1, palette=[eth_color] * len(df_eth['Protocol'].unique()), marker='o', linewidth=2.5)

    if not df_wifi.empty:
        sns.lineplot(data=df_wifi, x='X_Value', y='Bitrate (Mb/s)', hue='Protocol',
                     ax=ax2, palette=wifi_palette, marker='s')

    ax1.set_xlabel(xlabel)
    ax1.set_ylabel('Ethernet Bitrate (Mb/s)', color=eth_color, fontweight='bold')
    ax1.tick_params(axis='y', labelcolor=eth_color)
    ax1.grid(True, linestyle='--', alpha=0.5)

    ax2.set_ylabel('Wi-Fi Bitrate (Mb/s)', color='gray', fontweight='bold')
    
    handles1, labels1 = ax1.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(handles1 + handles2, labels1 + labels2, title='Protocols', bbox_to_anchor=(1.15, 1), loc='upper left')
    
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()

    plt.tight_layout()
    plt.savefig(filename)
    plt.close()

plot_dual_axis(df_tcp, 'TCP Goodput: Ethernet vs Wi-Fi', 'tcp_theory_new.png', 'MTU Size (Bytes)')
plot_dual_axis(df_udp, 'UDP Goodput: Ethernet vs Wi-Fi', 'udp_theory_new.png', 'Payload Length (Bytes)')
