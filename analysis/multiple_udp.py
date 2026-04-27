import os
import json
import re
import glob
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

def plot_multiple_udp_scenarios(parent_directory):
    """
    Scans a parent directory for subdirectories containing 'udp'.
    Parses the JSON files within them, renames the scenarios for the legend,
    computes detailed and overall statistics, and plots them with a dual Y-axis 
    (Ethernet on the left, Wi-Fi on the right).
    """
    raw_data = []

    scenario_mapping = {
        "isolated_2wifi_802.11g_udp_receive": "802.11g",
        "isolated_2wifi_802.11n_udp_receive": "802.11n",
        "isolated_2wifi_802.11g_udp_RTS_receive": "802.11g RTS/CTS",
        "isolated_2wifi_802.11n_udp_RTS_receive": "802.11n RTS/CTS",
        "noisy_2wifi_802.11n_udp_receive": "802.11n - Noisy",
        "isolated_hybrid_802.11n_udp_receive": "802.11n, 802.3",
        "isolated_2eth_802.3_udp_receive": "802.3",
        "isolated_2wifi_802.11n_udp_receive_bitrate": "802.11n",
    }

    # Look for all items in the parent directory
    try:
        subdirectories = [d for d in os.listdir(parent_directory) 
                          if os.path.isdir(os.path.join(parent_directory, d))]
    except FileNotFoundError:
        print(f"Error: Parent directory '{parent_directory}' not found.")
        return

    # Process each subdirectory that contains "udp"
    for subdir in subdirectories:
        if "udp" not in subdir.lower():
            continue  

        scenario_path = os.path.join(parent_directory, subdir)
        file_pattern = os.path.join(scenario_path, "*_gput_*.json")
        files = glob.glob(file_pattern)

        if not files:
            continue

        # Process each file in the matched scenario folder
        for file in files:
            match = re.search(r'.*_gput_(\d+)\.json$', os.path.basename(file))
            if not match:
                continue
            
            length = int(match.group(2))
            
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                print(f"Skipping unreadable file: {file}")
                continue

            clean_scenario_name = scenario_mapping.get(subdir, subdir)
            
            # Determine connection type for dual-axis plotting
            conn_type = 'Ethernet' if clean_scenario_name == "802.3" else 'Wi-Fi'

            # Extract every interval bitrate and tag it
            for interval in data.get('intervals', []):
                bps = interval.get('sum', {}).get('bits_per_second')
                if bps is not None:
                    raw_data.append({
                        'Scenario': clean_scenario_name,
                        'Type': conn_type,
                        'Payload Length (Bytes)': length,
                        'Bitrate (Mb/s)': bps / 1_000_000
                    })

    if not raw_data:
        print("No valid UDP data found across the directories.")
        return

    # Convert to a Pandas DataFrame
    df = pd.DataFrame(raw_data)

    print("\n" + "="*80)
    print(" DETAILED STATISTICS: Bitrate (Mb/s) by Scenario & Configuration")
    print("="*80)
    
    stats_df = df.groupby(['Scenario', 'Payload Length (Bytes)'])['Bitrate (Mb/s)'].agg(
        Min='min',
        Max='max',
        Average='mean',
        Std_Dev='std'
    ).reset_index()

    with pd.option_context('display.float_format', '{:.2f}'.format):
        print(stats_df.to_string(index=False))
        
    print("\n" + "="*80)
    print(" OVERALL SCENARIO AVERAGES (Across all configurations)")
    print("="*80)
    
    overall_stats_df = df.groupby('Scenario')['Bitrate (Mb/s)'].agg(
        Overall_Min='min',
        Overall_Max='max',
        Overall_Average='mean',
        Overall_Std='std'
    ).reset_index()

    with pd.option_context('display.float_format', '{:.2f}'.format):
        print(overall_stats_df.to_string(index=False))
        
    print("="*80 + "\n")

    sns.set_theme(style="whitegrid", context="notebook")
    
    fig, ax1 = plt.subplots(figsize=(20, 7))
    
    ax2 = ax1.twinx()

    df_eth = df[df['Type'] == 'Ethernet']
    df_wifi = df[df['Type'] == 'Wi-Fi']

    eth_color = 'darkgray'
    
    wifi_scenarios_count = len(df_wifi['Scenario'].unique())
    wifi_palette = sns.color_palette("tab10", n_colors=wifi_scenarios_count) if wifi_scenarios_count > 0 else []

    if not df_eth.empty:
        sns.lineplot(
            data=df_eth, x='Payload Length (Bytes)', y='Bitrate (Mb/s)', hue='Scenario',
            ax=ax1, palette=[eth_color], marker='o', estimator='mean', errorbar=('pi', 100), 
            linewidth=2.5, markersize=8
        )

    if not df_wifi.empty:
        sns.lineplot(
            data=df_wifi, x='Payload Length (Bytes)', y='Bitrate (Mb/s)', hue='Scenario',
            ax=ax2, palette=wifi_palette, marker='s', estimator='mean', errorbar=('pi', 100), 
            linewidth=2, markersize=6
        )

    ax1.set_xlabel('Payload Length (Bytes)', fontsize=12, labelpad=10)
    
    ax1.set_ylabel('Ethernet Bitrate (Mb/s)', color=eth_color, fontsize=12, fontweight='bold', labelpad=10)
    ax1.tick_params(axis='y', labelcolor=eth_color)
    ax1.set_ylim(bottom=0)
    ax1.grid(True, linestyle='--', alpha=0.5)

    ax2.set_ylabel('Wi-Fi Bitrate (Mb/s)', color='gray', fontsize=12, fontweight='bold', labelpad=10)
    ax2.tick_params(axis='y', labelcolor='gray')
    ax2.set_ylim(bottom=0)
    ax2.grid(False) 
    
    handles1, labels1 = ax1.get_legend_handles_labels() if ax1.get_legend() else ([], [])
    handles2, labels2 = ax2.get_legend_handles_labels() if ax2.get_legend() else ([], [])
    
    ax1.legend(handles1 + handles2, labels1 + labels2, title='Scenarios', 
               title_fontsize='13', fontsize='11', loc='lower left', bbox_to_anchor=(1.05, 0.1))
    
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()

    sns.despine(right=False) 
    
    plt.tight_layout(rect=[0, 0, 0.82, 1])

    plt.show()

if __name__ == "__main__":
    PARENT_DIRECTORY = '../measurements/udp' 
    
    plot_multiple_udp_scenarios(PARENT_DIRECTORY)