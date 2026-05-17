import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px

st.set_page_config(
    page_title="Tableau de bord – Analyse des ventes",
    page_icon="🛒",
    layout="wide",
)

@st.cache_data
def load_data():
    df = pd.read_excel("dataset_ventes_magasin.xlsx")
    df = df.rename(columns={
        "Catégorie de produit": "Catégorie",
        "Prix unitaire (€)":    "Prix unitaire",
    })
    df["Date de vente"]     = pd.to_datetime(df["Date de vente"])
    df["Chiffre d'affaires"] = df["Quantité vendue"] * df["Prix unitaire"]
    df["Mois"]               = df["Date de vente"].dt.to_period("M").astype(str)
    return df

df = load_data()
COLORS = px.colors.qualitative.Set2


def synthese(constats: list[str], strategie: str):
    st.subheader("📌 Synthèse & recommandation")
    for c in constats:
        st.markdown(f"- {c}")
    st.info(f"**Stratégie proposée :** {strategie}")


# ── SIDEBAR ───────────────────────────────────────────────────────────────────
st.sidebar.title("🛒 Analyse des ventes")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "📌 Navigation",
    [
        "🏠 Vue générale",
        "📦 Produits & Catégories",
        "🗺️ Analyse géographique",
        "📡 Canaux de vente",
        "👥 Comportement clients",
    ],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 🔍 Filtres")

villes     = st.sidebar.multiselect("🏙️ Villes",    sorted(df["Ville"].unique()),          default=sorted(df["Ville"].unique()))
categories = st.sidebar.multiselect("🗂️ Catégories", sorted(df["Catégorie"].unique()),      default=sorted(df["Catégorie"].unique()))
canaux     = st.sidebar.multiselect("📡 Canaux",     sorted(df["Canal de vente"].unique()), default=sorted(df["Canal de vente"].unique()))

date_min = df["Date de vente"].min().date()
date_max = df["Date de vente"].max().date()
date_range = st.sidebar.date_input("📅 Période", value=(date_min, date_max), min_value=date_min, max_value=date_max)

d_start = pd.to_datetime(date_range[0])
d_end   = pd.to_datetime(date_range[1] if len(date_range) > 1 else date_range[0])

dff = df[
    df["Ville"].isin(villes) &
    df["Catégorie"].isin(categories) &
    df["Canal de vente"].isin(canaux) &
    (df["Date de vente"] >= d_start) &
    (df["Date de vente"] <= d_end)
].copy()

if dff.empty:
    st.warning("⚠️ Aucune donnée pour les filtres sélectionnés.")
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 – VUE GÉNÉRALE  [Plotly]
# ══════════════════════════════════════════════════════════════════════════════
if page == "🏠 Vue générale":
    st.title("🏠 Vue générale des ventes")
    st.markdown("---")

    ca_total = dff["Chiffre d'affaires"].sum()
    pa_moyen = dff["Chiffre d'affaires"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("CA Total",       f"{ca_total:,.0f} €")
    col2.metric("Transactions",   f"{len(dff):,}")
    col3.metric("Qté vendue",     f"{dff['Quantité vendue'].sum():,}")
    col4.metric("Panier moyen",   f"{pa_moyen:,.0f} €")

    st.markdown("---")

    # Évolution mensuelle — Plotly line
    ca_mois = dff.groupby("Mois")["Chiffre d'affaires"].sum().reset_index()
    fig_line = px.line(
        ca_mois, x="Mois", y="Chiffre d'affaires", markers=True,
        title="📈 Évolution mensuelle du CA",
        labels={"Chiffre d'affaires": "CA (€)"},
        color_discrete_sequence=["#2196F3"],
    )
    fig_line.update_layout(hovermode="x unified")
    st.plotly_chart(fig_line, use_container_width=True)

    col_a, col_b = st.columns(2)

    # Répartition CA par catégorie — Plotly donut
    ca_cat = dff.groupby("Catégorie")["Chiffre d'affaires"].sum().reset_index()
    col_a.plotly_chart(
        px.pie(ca_cat, values="Chiffre d'affaires", names="Catégorie",
               title="🗂️ Répartition CA par catégorie",
               hole=0.4, color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    # CA par canal — Plotly bar
    ca_canal = dff.groupby("Canal de vente")["Chiffre d'affaires"].sum().reset_index()
    fig_bar = px.bar(
        ca_canal, x="Canal de vente", y="Chiffre d'affaires",
        title="📡 CA par canal", color="Canal de vente",
        color_discrete_sequence=COLORS, text_auto=".2s",
    )
    fig_bar.update_traces(textposition="outside")
    fig_bar.update_layout(showlegend=False)
    col_b.plotly_chart(fig_bar, use_container_width=True)

    with st.expander("📋 Tableau récapitulatif mensuel"):
        recap = dff.groupby("Mois").agg(
            Transactions=("Chiffre d'affaires", "count"),
            CA_Total=("Chiffre d'affaires", "sum"),
            Quantité=("Quantité vendue", "sum"),
        ).reset_index()
        recap["CA_Total"] = recap["CA_Total"].map("{:,.0f} €".format)
        st.dataframe(recap, use_container_width=True, hide_index=True)

    top_cat   = ca_cat.loc[ca_cat["Chiffre d'affaires"].idxmax(), "Catégorie"]
    top_canal = ca_canal.loc[ca_canal["Chiffre d'affaires"].idxmax(), "Canal de vente"]
    synthese(
        [
            f"Le CA total s'élève à **{ca_total:,.0f} €** pour **{len(dff)}** transactions.",
            f"La catégorie la plus performante est **{top_cat}**.",
            f"Le canal dominant est **{top_canal}**.",
        ],
        f"Concentrer les actions marketing sur {top_cat} via {top_canal} "
        "et surveiller l'évolution mensuelle pour anticiper les baisses.",
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 – PRODUITS & CATÉGORIES  [Plotly + Seaborn TP5]
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📦 Produits & Catégories":
    st.title("📦 Analyse par produits & catégories")
    st.markdown("---")

    metrique = st.selectbox("📊 Métrique :", ["Chiffre d'affaires", "Quantité vendue"])

    # Tous les produits — Plotly barh
    prod_data = dff.groupby("Nom du produit")[metrique].sum().sort_values(ascending=True).reset_index()
    st.plotly_chart(
        px.bar(prod_data, x=metrique, y="Nom du produit", orientation="h",
               title=f"🏆 {metrique} par produit",
               color=metrique, color_continuous_scale="Blues", text_auto=".2s"),
        use_container_width=True,
    )

    st.markdown("---")
    col1, col2 = st.columns(2)

    # CA mensuel par catégorie — Plotly stacked bar
    ca_cat_mois = dff.groupby(["Mois", "Catégorie"])["Chiffre d'affaires"].sum().reset_index()
    col1.plotly_chart(
        px.bar(ca_cat_mois, x="Mois", y="Chiffre d'affaires", color="Catégorie",
               title="📅 CA mensuel par catégorie", barmode="stack",
               color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    # Distribution des prix par catégorie — Seaborn boxplot (TP5)
    fig_box, ax = plt.subplots(figsize=(7, 4))
    sns.boxplot(data=dff, x="Catégorie", y="Prix unitaire", palette="Set2", ax=ax)
    ax.set_title("Distribution des prix par catégorie")
    ax.set_xlabel("Catégorie")
    ax.set_ylabel("Prix unitaire (€)")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    col2.pyplot(fig_box)
    plt.close(fig_box)

    st.markdown("---")

    # Prix vs Quantité — Plotly scatter (TP6)
    fig_scatter = px.scatter(
        dff, x="Prix unitaire", y="Quantité vendue",
        color="Catégorie", size="Chiffre d'affaires",
        hover_data=["Nom du produit", "Ville"],
        title="🔍 Prix vs Quantité (taille = CA)",
        color_discrete_sequence=COLORS,
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    with st.expander("📋 Données détaillées par produit"):
        detail = dff.groupby(["Catégorie", "Nom du produit"]).agg(
            CA=("Chiffre d'affaires", "sum"),
            Quantité=("Quantité vendue", "sum"),
            Prix_moyen=("Prix unitaire", "mean"),
        ).reset_index()
        detail["CA"]        = detail["CA"].map("{:,.0f} €".format)
        detail["Prix_moyen"] = detail["Prix_moyen"].map("{:,.2f} €".format)
        st.dataframe(detail, use_container_width=True, hide_index=True)

    best_prod = prod_data.iloc[-1]["Nom du produit"]
    best_cat  = dff.groupby("Catégorie")["Chiffre d'affaires"].sum().idxmax()
    synthese(
        [
            f"Le produit le plus performant est **{best_prod}**.",
            f"La catégorie la plus rentable est **{best_cat}**.",
            "Le boxplot révèle la dispersion des prix au sein de chaque catégorie.",
            "Le scatter montre si les produits chers compensent avec le volume ou non.",
        ],
        f"Renforcer le stock de **{best_prod}** et lancer des bundles autour de **{best_cat}**. "
        "Les produits à prix élevé et faible volume sont des candidats à la promotion ciblée.",
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 – ANALYSE GÉOGRAPHIQUE  [Plotly + Seaborn TP5]
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🗺️ Analyse géographique":
    st.title("🗺️ Analyse géographique")
    st.markdown("---")

    col1, col2 = st.columns(2)

    ca_ville = dff.groupby("Ville")["Chiffre d'affaires"].sum().sort_values(ascending=False).reset_index()
    fig_ville = px.bar(
        ca_ville, x="Ville", y="Chiffre d'affaires",
        title="🏙️ CA par ville", color="Ville",
        color_discrete_sequence=COLORS, text_auto=".2s",
    )
    fig_ville.update_traces(textposition="outside")
    fig_ville.update_layout(showlegend=False)
    col1.plotly_chart(fig_ville, use_container_width=True)

    tx_ville = dff.groupby("Ville").size().reset_index(name="Transactions")
    col2.plotly_chart(
        px.pie(tx_ville, values="Transactions", names="Ville",
               title="📊 Transactions par ville",
               hole=0.35, color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    st.markdown("---")

    # Heatmap ville × catégorie — Seaborn (TP5)
    heat_pivot = dff.pivot_table(
        index="Ville", columns="Catégorie",
        values="Chiffre d'affaires", aggfunc="sum", fill_value=0,
    )
    fig_heat, ax = plt.subplots(figsize=(10, 4))
    sns.heatmap(heat_pivot, annot=True, fmt=".0f", cmap="YlOrRd", linewidths=0.5, ax=ax)
    ax.set_title("Heatmap – CA (€) par ville et catégorie")
    plt.tight_layout()
    st.pyplot(fig_heat)
    plt.close(fig_heat)

    st.markdown("---")

    # Zoom ville — Plotly
    ville_zoom = st.selectbox("🔍 Zoomer sur une ville :", sorted(dff["Ville"].unique()))
    dff_ville  = dff[dff["Ville"] == ville_zoom]
    col3, col4 = st.columns(2)

    cat_v = dff_ville.groupby("Catégorie")["Chiffre d'affaires"].sum().reset_index()
    col3.plotly_chart(
        px.pie(cat_v, values="Chiffre d'affaires", names="Catégorie",
               title=f"🗂️ CA par catégorie – {ville_zoom}",
               hole=0.4, color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    prod_v = dff_ville.groupby("Nom du produit")["Quantité vendue"].sum().sort_values(ascending=True).reset_index()
    fig_prod_v = px.bar(
        prod_v, x="Quantité vendue", y="Nom du produit", orientation="h",
        title=f"📦 Quantités – {ville_zoom}",
        color="Quantité vendue", color_continuous_scale="Greens", text_auto=True,
    )
    fig_prod_v.update_traces(textposition="outside")
    col4.plotly_chart(fig_prod_v, use_container_width=True)

    ville_top = ca_ville.iloc[0]["Ville"]
    part_top  = 100 * ca_ville.iloc[0]["Chiffre d'affaires"] / ca_ville["Chiffre d'affaires"].sum()
    synthese(
        [
            f"**{ville_top}** génère le plus de CA ({part_top:.1f} % du total).",
            "La heatmap révèle quelles catégories dominent dans chaque ville.",
            f"À {ville_zoom}, les ventes se concentrent sur quelques catégories clés.",
        ],
        f"Déployer les bonnes pratiques de **{ville_top}** dans les villes moins performantes "
        f"et adapter l'assortiment à **{ville_zoom}** selon la heatmap.",
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 – CANAUX DE VENTE  [Plotly]
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📡 Canaux de vente":
    st.title("📡 Analyse par canal de vente")
    st.markdown("---")

    col1, col2 = st.columns(2)

    ca_canal = dff.groupby("Canal de vente")["Chiffre d'affaires"].sum().reset_index()
    col1.plotly_chart(
        px.pie(ca_canal, values="Chiffre d'affaires", names="Canal de vente",
               title="💰 Part de CA par canal", hole=0.45,
               color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    qte_canal = dff.groupby("Canal de vente")["Quantité vendue"].sum().reset_index()
    fig_qte = px.bar(
        qte_canal, x="Canal de vente", y="Quantité vendue",
        title="📦 Quantités par canal", color="Canal de vente",
        color_discrete_sequence=COLORS, text_auto=True,
    )
    fig_qte.update_traces(textposition="outside")
    fig_qte.update_layout(showlegend=False)
    col2.plotly_chart(fig_qte, use_container_width=True)

    st.markdown("---")

    # Évolution mensuelle par canal — Plotly line
    ca_canal_mois = dff.groupby(["Mois", "Canal de vente"])["Chiffre d'affaires"].sum().reset_index()
    fig_line_canal = px.line(
        ca_canal_mois, x="Mois", y="Chiffre d'affaires", color="Canal de vente",
        markers=True, title="📈 Évolution mensuelle par canal",
        color_discrete_sequence=COLORS,
    )
    fig_line_canal.update_layout(hovermode="x unified")
    st.plotly_chart(fig_line_canal, use_container_width=True)

    st.markdown("---")

    # Heatmap canal × catégorie — Plotly imshow (TP6)
    canal_cat = dff.pivot_table(
        index="Canal de vente", columns="Catégorie",
        values="Chiffre d'affaires", aggfunc="sum", fill_value=0,
    )
    fig_heat2 = px.imshow(
        canal_cat, title="🌡️ Heatmap CA : Canal × Catégorie",
        color_continuous_scale="Blues", text_auto=".0f", aspect="auto",
    )
    st.plotly_chart(fig_heat2, use_container_width=True)

    with st.expander("📋 Données par canal et catégorie"):
        st.dataframe(
            dff.groupby(["Canal de vente", "Catégorie"]).agg(
                CA=("Chiffre d'affaires", "sum"),
                Transactions=("Chiffre d'affaires", "count"),
                Quantité=("Quantité vendue", "sum"),
            ).reset_index(),
            use_container_width=True, hide_index=True,
        )

    canal_top    = ca_canal.loc[ca_canal["Chiffre d'affaires"].idxmax(), "Canal de vente"]
    canal_faible = ca_canal.loc[ca_canal["Chiffre d'affaires"].idxmin(), "Canal de vente"]
    synthese(
        [
            f"**{canal_top}** est le canal le plus rentable en CA.",
            f"**{canal_faible}** est le moins performant sur la période.",
            "La heatmap montre sur quelles catégories chaque canal excelle.",
        ],
        f"Investir davantage dans **{canal_top}** et améliorer l'expérience **{canal_faible}** "
        "(formation équipe, outils CRM). Adapter les offres par catégorie selon le canal.",
    )


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 – COMPORTEMENT CLIENTS  [Plotly + Matplotlib TP4]
# ══════════════════════════════════════════════════════════════════════════════
elif page == "👥 Comportement clients":
    st.title("👥 Analyse du comportement des clients")
    st.markdown("---")

    nb_top = st.slider("🏆 Nombre de top clients :", 5, 20, 10)

    top_clients = (
        dff.groupby("Client")["Chiffre d'affaires"]
        .sum().sort_values(ascending=False).head(nb_top).reset_index()
    )

    col1, col2 = st.columns(2)

    # Top N clients — Plotly bar
    fig_top = px.bar(
        top_clients, x="Client", y="Chiffre d'affaires",
        title=f"🏆 Top {nb_top} clients par CA",
        color="Chiffre d'affaires", color_continuous_scale="Purples", text_auto=".2s",
    )
    fig_top.update_traces(textposition="outside")
    col1.plotly_chart(fig_top, use_container_width=True)

    # Fréquence d'achat — Matplotlib histogram (TP4)
    freq_client = dff.groupby("Client").size()
    fig_hist, ax = plt.subplots(figsize=(6, 4))
    ax.hist(freq_client.values, bins=10, color="#9C27B0", edgecolor="white")
    ax.set_title("Fréquence d'achat par client")
    ax.set_xlabel("Nombre de transactions")
    ax.set_ylabel("Nombre de clients")
    plt.tight_layout()
    col2.pyplot(fig_hist)
    plt.close(fig_hist)

    st.markdown("---")

    # Zoom client — Plotly
    client_zoom = st.selectbox("🔍 Analyser un client :", sorted(dff["Client"].unique()))
    dff_client  = dff[dff["Client"] == client_zoom]
    col3, col4  = st.columns(2)

    cat_cl = dff_client.groupby("Catégorie")["Chiffre d'affaires"].sum().reset_index()
    col3.plotly_chart(
        px.pie(cat_cl, values="Chiffre d'affaires", names="Catégorie",
               title=f"🗂️ Catégories – {client_zoom}",
               hole=0.4, color_discrete_sequence=COLORS),
        use_container_width=True,
    )

    prod_cl = dff_client.groupby("Nom du produit")["Quantité vendue"].sum().sort_values(ascending=True).reset_index()
    fig_prod_cl = px.bar(
        prod_cl, x="Quantité vendue", y="Nom du produit", orientation="h",
        title=f"📦 Produits achetés – {client_zoom}",
        color="Quantité vendue", color_continuous_scale="Blues", text_auto=True,
    )
    fig_prod_cl.update_traces(textposition="outside")
    col4.plotly_chart(fig_prod_cl, use_container_width=True)

    st.markdown("---")

    # Distribution du CA par catégorie — Plotly box
    fig_box = px.box(
        dff, x="Catégorie", y="Chiffre d'affaires", color="Catégorie",
        title="📦 Distribution du CA par catégorie",
        color_discrete_sequence=COLORS, points="all",
    )
    st.plotly_chart(fig_box, use_container_width=True)

    with st.expander("📋 Synthèse de tous les clients"):
        synthese_df = dff.groupby("Client").agg(
            Transactions=("Chiffre d'affaires", "count"),
            CA_Total=("Chiffre d'affaires", "sum"),
            Panier_moyen=("Chiffre d'affaires", "mean"),
            Qté_totale=("Quantité vendue", "sum"),
        ).sort_values("CA_Total", ascending=False).reset_index()
        synthese_df["CA_Total"]     = synthese_df["CA_Total"].map("{:,.0f} €".format)
        synthese_df["Panier_moyen"] = synthese_df["Panier_moyen"].map("{:,.0f} €".format)
        st.dataframe(synthese_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    csv_data = dff.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Télécharger les données filtrées (CSV)",
        data=csv_data,
        file_name="ventes_filtrees.csv",
        mime="text/csv",
    )

    meilleur = top_clients.iloc[0]["Client"]
    pa_moyen = dff["Chiffre d'affaires"].mean()
    synthese(
        [
            f"**{meilleur}** est le client le plus rentable.",
            f"Le panier moyen global est de **{pa_moyen:,.0f} €**.",
            "La majorité des clients réalise peu d'achats : fort potentiel de fidélisation.",
        ],
        "Mettre en place un programme de fidélité pour les clients réguliers "
        "et des offres personnalisées pour les clients à fort CA.",
    )
