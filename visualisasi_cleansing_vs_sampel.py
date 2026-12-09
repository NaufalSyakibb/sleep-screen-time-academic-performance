"""Membuat visualisasi perbandingan data hasil cleansing dan sampel Slovin."""
import pandas as pd
import matplotlib.pyplot as plt

clean = pd.read_csv('dataset_hasil_cleansing.csv')
sample = pd.read_csv('sampel_slovin_stratified.csv')

fig, axes = plt.subplots(2, 3, figsize=(15, 8))
for ax, col, title, xlabel in [
    (axes[0, 0], 'avg_sleep_hours_weekday', 'Distribusi Durasi Tidur', 'Jam'),
    (axes[0, 1], 'daily_screen_time_hours', 'Distribusi Screen Time Harian', 'Jam'),
    (axes[0, 2], 'cgpa', 'Distribusi CGPA', 'CGPA'),
]:
    ax.hist(clean[col], bins=18, density=True, alpha=.45, label='Hasil cleansing (N=500)')
    ax.hist(sample[col], bins=18, density=True, alpha=.65, label='Sampel Slovin (n=223)')
    ax.set(title=title, xlabel=xlabel, ylabel='Densitas')
    ax.legend(fontsize=8); ax.grid(alpha=.2)

prop = pd.DataFrame({
    'Hasil cleansing': clean['chronotype'].value_counts(normalize=True) * 100,
    'Sampel Slovin': sample['chronotype'].value_counts(normalize=True) * 100,
}).loc[['Early Bird', 'Intermediate', 'Night Owl']]
prop.plot.bar(ax=axes[1, 0])
axes[1, 0].set(title='Proporsi Chronotype', ylabel='Persentase (%)', xlabel='')
axes[1, 0].tick_params(axis='x', rotation=0); axes[1, 0].grid(axis='y', alpha=.2)

sample.boxplot(column='cgpa', by='chronotype', ax=axes[1, 1])
axes[1, 1].set(title='CGPA Sampel menurut Chronotype', xlabel='Chronotype', ylabel='CGPA')
fig.suptitle('')

for name, group in sample.groupby('chronotype'):
    axes[1, 2].scatter(group['avg_sleep_hours_weekday'], group['cgpa'], alpha=.65, label=name)
axes[1, 2].set(title='Durasi Tidur vs CGPA (Sampel)', xlabel='Tidur weekday (jam)', ylabel='CGPA')
axes[1, 2].legend(fontsize=8); axes[1, 2].grid(alpha=.2)

plt.tight_layout()
plt.savefig('visualisasi_cleansing_vs_sampel.png', dpi=200, bbox_inches='tight')
plt.show()
