import pandas as pd
import numpy as np
import streamlit as st
import toytree
import toyplot
import toyplot.browser
import toyplot.svg
import io
from streamlit_plotly_events import plotly_events
import plotly.express as px

# Layout
st.set_page_config(layout="wide")
st.title("🧬 UMAP and Phylogenetic Tree Viewer")

# ---------- LEFT COLUMN: UMAP ----------
left_col, right_col = st.columns([1, 3])

with left_col:
    st.header("📊 UMAP Embedding")

    @st.cache_data
    def load_data():
        return pd.read_parquet('/data/df.parquet')

    umap_df = load_data()
    # Downsample to 10k points for visualization
    DISPLAY_N = 250_000
    sample_df = umap_df.sample(DISPLAY_N, random_state=42).reset_index(drop=True)
    
    fig_umap = px.scatter(
        sample_df, x="umap_1", y="umap_2",
        width=500, height=500, title="UMAP",
    ).update_traces(marker=dict(color='red', opacity=0.2, size=1))
    event = st.plotly_chart(fig_umap, on_select="rerun", use_container_width=True)

    if len(event['selection']['points']) > 0:
        selected_points = event['selection']['points']
        x_min = min(x['x'] for x in selected_points) 
        x_max = max(x['x'] for x in selected_points) 
        y_min = min(x['y'] for x in selected_points) 
        y_max = max(x['y'] for x in selected_points)    

# ---------- RIGHT COLUMN: TREE ----------
with right_col:
    st.header("🌳 Phylogenetic Tree")

    @st.cache_data
    def load_tree():
        metadata = pd.read_csv("/data/447_filename_to_species_manually_curated.csv")
        common_names_dict = dict(zip(metadata.filename, metadata.common_name))
        tree = toytree.tree("/data/447-mammalian-2022v1.nh")
        tip_labels = tree.get_tip_labels()
        common_tip_labels = [common_names_dict[x] for x in tip_labels]
        return tree, metadata, common_tip_labels

    tree, metadata, labels = load_tree()
    print(len(event['selection']['points']))
    if len(event['selection']['points']) == 0:
        canvas, axes, mark = tree.draw(
            layout="c",
            width=1800,
            height=1800,
            use_edge_lengths=False,
            node_labels=False,
            edge_type='c',
            tip_labels_colors="gray",
            tip_labels=labels
        )
    else:
        # Optionally: subset full dataframe
        selected = umap_df[
            (umap_df["umap_1"] >= x_min) & (umap_df["umap_1"] <= x_max) &
            (umap_df["umap_2"] >= y_min) & (umap_df["umap_2"] <= y_max)
        ]
        
        n_selected = len(selected)
        st.write(f"Selected {n_selected} points")
        col_sums = selected[metadata.filename].sum(axis=0).values
        selected_species = [species for i, species in enumerate(metadata.filename) if col_sums[i] > (0.5*n_selected)]

        tip_colors = ['red' if species in selected_species else 'gray' for species in tree.get_tip_labels()]
        st.write(f"# species selected: {len(selected_species):,}")

        # tip_colors = ['red' if col > (.9*n_selected) else 'gray' for i, col in enumerate(col_sums)]
        # tip_colors = dict(zip(metadata.filename, tip_colors))
        canvas, axes, mark = tree.draw(
            layout="c",
            width=1800,
            height=1800,
            use_edge_lengths=False,
            node_labels=False,
            edge_type='c',
            tip_labels_colors=tip_colors,
            tip_labels=labels
        )

    #toytree.save(canvas, '/tmp/tree.png')

    #st.image('/tmp/tree.png', caption="Phylogenetic Tree", use_container_width=True)
    # # Export SVG and render in Streamlit
    # svg_data = toyplot.svg.render(canvas)
    # st.components.v1.html(svg_data, height=700, width=700, scrolling=True)
