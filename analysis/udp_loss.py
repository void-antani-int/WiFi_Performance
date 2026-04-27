import os
import json
import re
import glob
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

def plot_udp_packet_loss(parent_directory):
    """
    Scans a parent directory for subdirectories containing 'udp'.
    Parses the JSON files, extracts the packet loss percentage per interval,
    and plots the average packet loss vs. payload length for all scenarios.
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

    try:
        subdirectories = [d for d in os.listdir(parent_directory) 
                          if os.path.isdir(os.path.join(parent_directory, d))]
    except FileNotFoundError:
        print(f"Error: Parent directory '{parent_directory}' not found.")
        return

    for subdir in subdirectories:
        if "udp" not in subdir.lower():
            continue  

        scenario_path = os.path.join(parent_directory, subdir)
        file_pattern = os.path.join(scenario_path, "*_gput_*.json")
        files = glob.glob(file_pattern)

        if not files:
            continue

        for file in files:
            match = re.search(r'.*_gput_(\d+)\.json$', os.path.basename(file))
            if not match:
                continue
            
            length = int(match.group(1))
            
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                print(f"Skipping unreadable file: {file}")
                continue

            clean_scenario_name = scenario_mapping.get(subdir, subdir)

            for interval in data.get('intervals', []):
                lost_pct = interval.get('sum', {}).get('lost_percent')
                if lost_pct is not None:
                    raw_data.append({
                        'Scenario': clean_scenario_name,
                        'Payload Length (Bytes)': length,
                        'Packet Loss (%)': lost_pct
                    })

    if not raw_data:
        print("No valid packet loss data found across the directories.")
        return

    df = pd.DataFrame(raw_data)

    print("\n" + "="*80)
    print(" OVERALL SCENARIO AVERAGES: Packet Loss (%)")
    print("="*80)
    
    overall_stats_df = df.groupby('Scenario')['Packet Loss (%)'].agg(
        Min='min',
        Max='max',
        Average='mean',
        Std_Dev='std'
    ).reset_index()

    with pd.option_context('display.float_format', '{:.2f}'.format):
        print(overall_stats_df.to_string(index=False))
        
    print("="*80 + "\n")

    sns.set_theme(style="whitegrid", context="notebook")
    
    fig, ax = plt.subplots(figsize=(14, 7))
    
    scenario_count = len(df['Scenario'].unique())
    palette = sns.color_palette("tab10", n_colors=scenario_count)

    sns.lineplot(
        data=df, 
        x='Payload Length (Bytes)', 
        y='Packet Loss (%)',
        hue='Scenario',       
        estimator='mean',
        errorbar=('pi', 100), 
        marker='o',           
        markersize=8,
        linewidth=2.5,
        palette=palette,
        ax=ax
    )

    ax.set_xlabel('Payload Length (Bytes)', fontsize=12, labelpad=10)
    ax.set_ylabel('Packet Loss (%)', fontsize=12, fontweight='bold', labelpad=10)
    
    ax.set_ylim(bottom=0)
    ax.grid(True, linestyle='--', alpha=0.5)
    
    ax.legend(title='Scenarios', title_fontsize='13', fontsize='11', 
              loc='lower left', bbox_to_anchor=(1.02, 0.1))

    sns.despine() 
    
    plt.tight_layout(rect=[0.05, 0, 0.82, 0.95])

    plt.show()

if __name__ == "__main__":
    PARENT_DIRECTORY = '../measurements' 
    
    plot_udp_packet_loss(PARENT_DIRECTORY)