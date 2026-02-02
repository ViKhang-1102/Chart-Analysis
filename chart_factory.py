"""
Chart factory: plotting functions and annotation helpers.
All percent-based plotting by default (normalization applied before plotting).
"""
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
import random
from typing import List, Optional
import textwrap
from data_loader import value_counts_percent, is_multiselect

# Default style
DEFAULT_FIGSIZE = (12, 7)
PALETTES = ['Set2', 'Pastel1', 'bright', 'muted']


def choose_palette(seed: Optional[int] = None):
    if seed is not None:
        random.seed(seed)
    name = random.choice(PALETTES)
    try:
        pal = sns.color_palette(name)
    except Exception:
        pal = sns.color_palette('Set2')
    return pal


# Annotation helpers

def annotate_percent_vertical(ax):
    for p in ax.patches:
        try:
            h = p.get_height()
            if h == 0:
                continue
            ax.text(p.get_x() + p.get_width() / 2., h + 0.5, f"{h:.1f}%", ha='center', va='bottom', fontsize=10)
        except Exception:
            continue


def annotate_percent_horizontal(ax):
    for p in ax.patches:
        try:
            w = p.get_width()
            if w == 0:
                continue
            ax.text(w + 0.5, p.get_y() + p.get_height() / 2., f"{w:.1f}%", va='center', fontsize=10)
        except Exception:
            continue


def annotate_percent_stacked(ax, threshold=5):
    for c in ax.containers:
        for p in c:
            try:
                h = p.get_height()
                if h <= 0:
                    continue
                # compute percent - stacked chart uses percent already
                if h >= threshold:
                    x = p.get_x() + p.get_width() / 2.
                    y = p.get_y() + h / 2.
                    ax.text(x, y, f"{h:.1f}%", ha='center', va='center', fontsize=9, color='white', fontweight='bold')
            except Exception:
                continue


# Plot functions

def wrap_label(s: str, width: int = 25) -> str:
    return textwrap.fill(s, width)


def plot_single_bar_percent(series, title: str, orientation: str = 'vertical', palette_seed: Optional[int] = None, save_path: Optional[Path] = None, show: bool = False):
    # Use processed percent + counts (handles multi-select)
    dfp = value_counts_percent(series)
    if dfp.empty:
        print(f"No data to plot for '{title}'")
        return
    vals = dfp.set_index('value')['percent'].sort_values(ascending=True)
    counts = dfp.set_index('value')['count']

    pal = choose_palette(palette_seed)
    plt.figure(figsize=DEFAULT_FIGSIZE)
    ax = vals.plot(kind='barh' if orientation == 'horizontal' else 'bar', color=pal)

    # set labels and rotation/wrapping
    if orientation == 'horizontal':
        ax.set_xlabel('Percent')
        ax.set_ylabel('')
        ax.set_title(title)
        ax.grid(axis='x', linestyle='--', alpha=0.4)
        # annotate with percent and counts
        for i, (label, pct) in enumerate(vals.items()):
            cnt = counts.get(label, 0)
            ax.text(pct + max(0.5, 0.01*vals.max()), i, f"{pct:.1f}% (n={cnt})", va='center', fontsize=9)
        # wrap y labels
        ax.set_yticklabels([wrap_label(l) for l in vals.index])
    else:
        ax.set_ylabel('Percent')
        ax.set_xlabel('')
        ax.set_title(title)
        ax.grid(axis='y', linestyle='--', alpha=0.4)
        # wrap x labels
        ax.set_xticklabels([wrap_label(l) for l in vals.index], rotation=30, ha='right')
        # annotate above bars
        for p in ax.patches:
            h = p.get_height()
            x = p.get_x()
            y = p.get_y()
            # p.get_height is value for vertical bar
            pct = h
            # find label by using index order
            idx = int(round(p.get_x() + p.get_width())) if False else None
        # simpler: iterate values by position
        for i, (label, pct) in enumerate(vals.items()):
            cnt = counts.get(label, 0)
            ax.text(i, pct + max(0.5, 0.01*vals.max()), f"{pct:.1f}%\n(n={cnt})", ha='center', va='bottom', fontsize=9)

    plt.tight_layout()
    if save_path:
        plt.savefig(save_path)
    if show:
        plt.show()
    plt.close()


def plot_horizontal_bar_percent(series, title: str, palette_seed: Optional[int] = None, save_path: Optional[Path] = None, show: bool = False):
    return plot_single_bar_percent(series, title, orientation='horizontal', palette_seed=palette_seed, save_path=save_path, show=show)


def plot_pie_percent(series, title: str, donut: bool = False, palette_seed: Optional[int] = None, save_path: Optional[Path] = None, show: bool = False):
    df = series.fillna('(Missing)').astype(str).value_counts(normalize=True) * 100
    pal = choose_palette(palette_seed)
    plt.figure(figsize=DEFAULT_FIGSIZE)
    ax = df.plot(kind='pie', labels=df.index, autopct='%1.1f%%', colors=pal)
    ax.set_ylabel('')
    ax.set_title(title)
    if donut:
        # draw circle
        centre_circle = plt.Circle((0, 0), 0.70, fc='white')
        fig = plt.gcf()
        fig.gca().add_artist(centre_circle)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path)
    if show:
        plt.show()
    plt.close()


def plot_grouped_bar_percent(df_list: List[pd.Series], labels: List[str], title: str, orientation: str = 'vertical', palette_seed: Optional[int] = None, save_path: Optional[Path] = None, show: bool = False):
    # Build DataFrame where each column is percent distribution for that question
    all_cats = set()
    per_dfs = []
    for s in df_list:
        d = value_counts_percent(s)
        per_dfs.append(d.set_index('value'))
        all_cats.update(d['value'].tolist())
    cats = sorted(all_cats)
    mat = pd.DataFrame(index=cats)
    for d, lbl in zip(per_dfs, labels):
        mat[lbl] = d.reindex(cats)['percent'].fillna(0)
    # Detect raw counts (values exceeding 100 or column sums > 100) and convert to percent
    try:
        col_sums = mat.sum(axis=0)
        if (col_sums.max() > 100) or (mat.max().max() > 100):
            print("Detected counts in grouped data — converting to percent per question for display.")
            mat = (mat.div(col_sums, axis=1) * 100).fillna(0)
    except Exception:
        pass
    pal = choose_palette(palette_seed)
    plt.figure(figsize=DEFAULT_FIGSIZE)
    if orientation == 'horizontal':
        ax = mat.plot(kind='barh', color=pal)
        # annotate percentages with counts per label
        for i, col in enumerate(mat.columns):
            series_pct = mat[col]
            # get counts mapping from per_dfs
            counts = per_dfs[i]['count'] if 'count' in per_dfs[i].columns else None
            for j, val in enumerate(series_pct):
                cnt = counts.get(series_pct.index[j], 0) if counts is not None else ''
                if val > 0:
                    ax.text(val + 0.5, j, f"{val:.1f}% (n={cnt})", va='center', fontsize=8)
        ax.set_yticklabels([wrap_label(l) for l in mat.index])
    else:
        ax = mat.plot(kind='bar', color=pal)
        ax.set_xticklabels([wrap_label(l) for l in mat.index], rotation=30, ha='right')
        for i, col in enumerate(mat.columns):
            series_pct = mat[col]
            counts = per_dfs[i]['count'] if 'count' in per_dfs[i].columns else None
            for idx, val in enumerate(series_pct):
                cnt = counts.get(series_pct.index[idx], 0) if counts is not None else ''
                if val > 0:
                    # place text above bar group - find x position
                    ax.text(idx + i*(0.8/len(mat.columns)) - 0.4, val + 0.5, f"{val:.1f}% (n={cnt})", fontsize=8, rotation=0)
    ax.set_ylabel('Percent')
    ax.set_title(title)
    ax.legend(title='Questions', bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(axis='x' if orientation == 'horizontal' else 'y', linestyle='--', alpha=0.4)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, bbox_inches='tight')
    if show:
        plt.show()
    plt.close()


def plot_stacked_bar_percent(df_list: List[pd.Series], labels: List[str], title: str, orientation: str = 'vertical', palette_seed: Optional[int] = None, save_path: Optional[Path] = None, show: bool = False):
    # Build matrix of percent per question per category
    per_dfs = [value_counts_percent(s).set_index('value') for s in df_list]
    all_cats = set()
    for d in per_dfs:
        all_cats.update(d.index.tolist())
    cats = sorted(all_cats)
    mat = pd.DataFrame(index=cats)
    for d, lbl in zip(per_dfs, labels):
        mat[lbl] = d.reindex(cats)['percent'].fillna(0)
    pal = choose_palette(palette_seed)
    plt.figure(figsize=DEFAULT_FIGSIZE)
    if orientation == 'horizontal':
        ax = mat.plot(kind='barh', stacked=True, color=pal)
        annotate_percent_stacked(ax)
        ax.set_yticklabels([wrap_label(l) for l in mat.index])
    else:
        ax = mat.plot(kind='bar', stacked=True, color=pal)
        annotate_percent_stacked(ax)
        ax.set_xticklabels([wrap_label(l) for l in mat.index], rotation=30, ha='right')
    ax.set_ylabel('Percent')
    ax.set_title(title)
    ax.legend(title='Questions', bbox_to_anchor=(1.05, 1), loc='upper left')
    ax.grid(axis='x', linestyle='--', alpha=0.4)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, bbox_inches='tight')
    if show:
        plt.show()
    plt.close()


def plot_bar_plus_line(series_bar, series_line, title: str, orientation: str = 'vertical', palette_seed: Optional[int] = None, save_path: Optional[Path] = None):
    # bar: percent
    df_bar = series_bar.fillna('(Missing)').astype(str).value_counts(normalize=True) * 100
    df_line = series_line.dropna().astype(float)
    pal = choose_palette(palette_seed)
    plt.figure(figsize=DEFAULT_FIGSIZE)
    ax = plt.gca()
    if orientation == 'horizontal':
        df_bar.sort_values().plot(kind='barh', color=pal, ax=ax)
        ax2 = ax.twinx()
        # line over categories (use same order)
        # Note: alignment may be approximate; user should select compatible series
        ax2.plot(df_line.values, color='black')
        annotate_percent_horizontal(ax)
    else:
        df_bar.plot(kind='bar', color=pal, ax=ax)
        ax2 = ax.twinx()
        ax2.plot(df_line.values, color='black')
        annotate_percent_vertical(ax)
    ax.set_title(title)
    ax.grid(axis='x', linestyle='--', alpha=0.4)
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path)
    plt.close()
