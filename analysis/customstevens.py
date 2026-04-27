import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt

# Load the data
print("Loading CSV data...")
df = pd.read_csv('./iperf_data.csv')

# Clean the data
# Drop any rows that might be missing sequence numbers or streams
df = df.dropna(subset=['frame.time_relative', 'tcp.stream', 'tcp.seq'])

# Ensure data types are numeric (forces conversion, dropping weird tshark artifacts if any)
df['frame.time_relative'] = pd.to_numeric(df['frame.time_relative'], errors='coerce')
df['tcp.stream'] = pd.to_numeric(df['tcp.stream'], errors='coerce')
df['tcp.seq'] = pd.to_numeric(df['tcp.seq'], errors='coerce')
df = df.dropna()
df = df.groupby('tcp.stream').filter(lambda x: len(x) >= 100)

# Normalize the data
# Calculate relative sequence numbers (subtract the minimum sequence number of each stream)
df['relative_seq'] = df.groupby('tcp.stream')['tcp.seq'].transform(lambda x: x - x.min())

# Calculate relative time (so every benchmark curve starts at X = 0)
df['relative_time'] = df.groupby('tcp.stream')['frame.time_relative'].transform(lambda x: x - x.min())

# Convert sequence numbers to Megabytes for a cleaner Y-axis (optional but recommended for iperf3)
df['relative_seq_mb'] = df['relative_seq'] / (1024 * 1024)

plt.figure(figsize=(14, 8))

sns.lineplot(
    data=df, 
    x='relative_time', 
    y='relative_seq_mb', 
    hue='tcp.stream', 
    palette='tab20', 
    linewidth=1.5,
    alpha=0.8
)

plt.xlabel('Relative Time (seconds)', fontsize=12)
plt.ylabel('Relative Sequence Number (Megabytes)', fontsize=12)

plt.legend(title='TCP Stream ID', bbox_to_anchor=(1.05, 1), loc='upper left', borderaxespad=0.)

plt.grid(True, linestyle='--', alpha=0.6)
plt.tight_layout()

plt.savefig('802.11n_tcp_stevens.png', dpi=300)
plt.show()