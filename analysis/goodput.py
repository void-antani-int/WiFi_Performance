import os
import subprocess
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io

def extract_stream_data(pcap_path, stream_id, scenario_name):
    """
    Uses tshark to extract the relative time and TCP payload length for a specific stream.
    Normalizes the time so the stream starts exactly at 0.0 seconds.
    """
    if not os.path.exists(pcap_path):
        print(f"Error: PCAP file not found at {pcap_path}")
        return pd.DataFrame()

    print(f"Extracting Stream {stream_id} from {scenario_name}...")
    
    # Extract relative time and tcp payload length using tshark
    cmd = [
        'tshark', '-r', pcap_path,
        '-Y', f'tcp.stream=={stream_id}',
        '-T', 'fields',
        '-e', 'frame.time_relative',
        '-e', 'tcp.len',
        '-E', 'separator=,'
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running tshark: {e}")
        return pd.DataFrame()

    # Read the tshark output into a DataFrame
    df = pd.read_csv(io.StringIO(result.stdout), names=['Time', 'TCP_Len'])
    
    # Clean data: Replace empty tcp.len (pure ACKs) with 0, drop unparseable rows
    df['TCP_Len'] = pd.to_numeric(df['TCP_Len'], errors='coerce').fillna(0)
    df['Time'] = pd.to_numeric(df['Time'], errors='coerce')
    df.dropna(subset=['Time'], inplace=True)
    
    # Shift all timestamps so the very first packet of this stream is at t=0
    if not df.empty:
        df['Time'] = df['Time'] - df['Time'].min()
    
    df['Scenario'] = scenario_name
    df['Stream'] = stream_id
    
    return df

def calculate_smoothed_throughput(df, window_seconds=0.1):
    """
    Calculates the smoothed average throughput based on a moving average window.
    """
    if df.empty:
        return df

    # Convert Time to a datetime object so we can use pandas time-based rolling windows
    df['Datetime'] = pd.to_datetime(df['Time'], unit='s')
    df.set_index('Datetime', inplace=True)
    df.sort_index(inplace=True)

    # Calculate rolling sum of bytes over the specified window
    window_str = f'{int(window_seconds * 1000)}ms'
    rolling_bytes = df['TCP_Len'].rolling(window_str).sum()

    # Convert bytes to bits, divide by window duration (in seconds), then convert to Mbps
    df['Goodput (Mb/s)'] = (rolling_bytes * 8) / (window_seconds * 1_000_000)

    # Reset index to bring time back as a standard column for plotting
    df.reset_index(inplace=True)
    
    return df

def plot_wireshark_throughput(streams_config, window_seconds=0.1):
    """
    Processes the PCAP configurations, calculates statistics, and generates 
    a single combined goodput plot using a sea green palette.
    """
    all_data = []

    for config in streams_config:
        raw_df = extract_stream_data(config['path'], config['stream'], config['name'])
        processed_df = calculate_smoothed_throughput(raw_df, window_seconds=window_seconds)
        if not processed_df.empty:
            all_data.append(processed_df)

    if not all_data:
        print("No data could be extracted. Check your file paths and tshark installation.")
        return

    # Combine all stream data
    df = pd.concat(all_data, ignore_index=True)

    print("\n" + "="*80)
    print(f" OVERALL GOODPUT AVERAGES (MA Window: {window_seconds}s)")
    print("="*80)
    
    # Filter out initial 0s where window hasn't accumulated data yet to get a fair average
    active_traffic = df[df['Goodput (Mb/s)'] > 0]
    
    stats_df = active_traffic.groupby(['Scenario', 'Stream'])['Goodput (Mb/s)'].agg(
        Min='min',
        Max='max',
        Average='mean',
        Std_Dev='std'
    ).reset_index()

    with pd.option_context('display.float_format', '{:.2f}'.format):
        print(stats_df.to_string(index=False))
        
    print("="*80 + "\n")

    sns.set_theme(style="whitegrid", context="notebook")
    fig, ax = plt.subplots(figsize=(18, 7))

    num_scenarios = len(df['Scenario'].unique())
    sea_green_palette = sns.light_palette("seagreen", n_colors=num_scenarios + 2)[2:]

    sns.lineplot(
        data=df, 
        x='Time', 
        y='Goodput (Mb/s)', 
        hue='Scenario',
        ax=ax, 
        palette=sea_green_palette, 
        linewidth=2
    )

    
    ax.set_xlabel('Relative Stream Time (s)', fontsize=12, labelpad=10)
    
    ax.set_ylabel('Goodput (Mb/s)', fontsize=12, fontweight='bold', labelpad=10)
    ax.set_ylim(bottom=0)
    
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles, labels, title='Scenarios', loc='upper right', frameon=True, shadow=True)

    sns.despine() 
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    MA_WINDOW_SECONDS = 0.1
    
    STREAMS_CONFIG = [
        {
            "name": "802.11n",
            "path": "../measurements/tcp/isolated_2wifi_802.11n_tcp_receive/all.pcapng",
            "stream": 2119
        },
        {
            "name": "802.11g",
            "path": "../measurements/tcp/isolated_2wifi_802.11g_tcp_receive/all.pcapng",
            "stream": 2205
        }
    ]
    
    plot_wireshark_throughput(STREAMS_CONFIG, window_seconds=MA_WINDOW_SECONDS)