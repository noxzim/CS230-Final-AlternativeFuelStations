"""
Class: CS230--Section 5
Name: Nikholas Forneiro
Description: Final Project on Alternative Fuel Stations in MA
I pledge that I have completed the programming assignment independently.
I have not copied the code from a student or any source.
I have not given my code to any student.
"""

import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import pydeck as pdk

st.set_page_config(page_title="MA Alternative Fuel Stations Explorer", layout="wide")


def load_and_clean_data(filename="AlternateFuelStationsMA.csv", drop_na=True):
    df = pd.read_csv(filename)
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
    if drop_na:
        df = df.dropna(
            subset=["station_name", "city", "fuel_type_code", "access_code", "latitude", "longitude"]
        )
    df = df.drop_duplicates()
    return df


def get_city_fuel_summary(df, city):
    df_city = df[df["city"] == city]
    summary = df_city.groupby("fuel_type_code").size().reset_index(name="count")
    if summary.empty:
        max_row = None
    else:
        max_row = summary.loc[summary["count"].idxmax()]
    return summary, max_row


def filter_stations(df, city_filter=None, fuel_filter=None):
    df_filtered = df.copy()
    mask = pd.Series(True, index=df_filtered.index)

    if city_filter and city_filter != "All Cities":
        mask = mask & (df_filtered["city"] == city_filter)
    if fuel_filter and fuel_filter != "All Fuel Types":
        mask = mask & (df_filtered["fuel_type_code"] == fuel_filter)

    return df_filtered[mask]


def get_fuel_color_map():
    color_map = {
        "ELEC": [0, 122, 255],
        "BD": [255, 165, 0],
        "E85": [128, 0, 128],
        "LPG": [0, 200, 0],
        "CNG": [255, 0, 0],
        "LNG": [0, 255, 255],
        "HY": [255, 20, 147],
    }
    return color_map


def build_city_fuel_pivot(df):
    pivot = df.pivot_table(
        index="city", columns="fuel_type_code", values="station_name", aggfunc="count", fill_value=0
    )
    pivot = pivot.sort_index()
    return pivot


def main():
    df = load_and_clean_data()

    st.title("Massachusetts Alternative Fuel Stations Explorer")
    st.subheader("Welcome!")
    st.markdown(
        """
This interactive dashboard helps you explore alternative fuel infrastructure across Massachusetts.
Use the filters in the sidebar to change city, fuel type, and minimum station counts.
"""
    )

    cities = sorted(df["city"].unique())
    fuels = sorted(df["fuel_type_code"].unique())

    default_city = "Boston"
    default_fuel = "ELEC"

    city_default_index = cities.index(default_city) if default_city in cities else 0
    fuel_default_index = fuels.index(default_fuel) if default_fuel in fuels else 0

    city_fuel_counts = df.groupby(["city", "fuel_type_code"]).size().reset_index(name="count")
    global_max_count = int(city_fuel_counts["count"].max())

    st.sidebar.header("🔎 Filters")

    st.sidebar.markdown("### Query 1 Filters")
    selected_city_q1 = st.sidebar.selectbox(
        "Select a city:", cities, index=city_default_index, key="q1_city"
    )

    min_count_q1 = st.sidebar.slider(
        "Minimum number of stations to display by fuel type:",
        min_value=0,
        max_value=global_max_count,
        value=0,
        key="q1_min_count",
    )
    st.sidebar.markdown("---")

    st.sidebar.markdown("### Query 2 Filters")
    city_options_q2 = ["All Cities"] + cities
    selected_city_q2 = st.sidebar.selectbox(
        "Select a city for the map:", city_options_q2, index=0, key="q2_city"
    )

    fuel_options_q2 = ["All Fuel Types"] + fuels
    selected_fuel_q2 = st.sidebar.selectbox(
        "Select a fuel type for the map:", fuel_options_q2, index=0, key="q2_fuel"
    )
    st.sidebar.markdown("---")

    st.sidebar.markdown("### Query 3 Filters")
    selected_fuel_q3 = st.sidebar.selectbox(
        "Select a fuel type for the access chart:",
        fuels,
        index=fuel_default_index,
        key="q3_fuel",
    )
    st.sidebar.markdown("---")

    st.header("Query 1: 🔌 Number of Stations by Fuel Type in Selected City")

    summary_q1, max_row_q1 = get_city_fuel_summary(df, selected_city_q1)

    if summary_q1.empty:
        st.warning(f"No stations found in {selected_city_q1}.")
    else:
        if min_count_q1 > 0:
            summary_q1 = summary_q1[summary_q1["count"] >= min_count_q1]

        if summary_q1.empty:
            st.warning("No fuel types meet the minimum count.")
        else:
            left, center, right = st.columns([1, 3, 1])
            with center:
                fig1, ax1 = plt.subplots(figsize=(5, 3.5))
                sns.barplot(
                    data=summary_q1,
                    x="fuel_type_code",
                    y="count",
                    palette="Blues_r",
                    ax=ax1,
                )
                ax1.set_title(f"Fuel Types in {selected_city_q1}", fontsize=14)
                ax1.set_xlabel("Fuel Type", fontsize=11)
                ax1.set_ylabel("Count", fontsize=11)
                ax1.tick_params(labelsize=9)
                st.pyplot(fig1)

            if max_row_q1 is not None:
                st.info(
                    f"Most common fuel type in {selected_city_q1}: "
                    f"**{max_row_q1['fuel_type_code']}** ({int(max_row_q1['count'])} stations)"
                )

    st.markdown("---")

    st.header("Query 2: 🗺️ Massachusetts Alternative Fuel Stations Map")

    df_map = filter_stations(df, city_filter=selected_city_q2, fuel_filter=selected_fuel_q2)

    if df_map.empty:
        st.warning("No stations match the selected city and fuel type.")
    else:
        avg_lat = df_map["latitude"].mean()
        avg_lon = df_map["longitude"].mean()

        color_map = get_fuel_color_map()

        df_map["color"] = [
            color_map.get(f, [80, 80, 80]) for f in df_map["fuel_type_code"]
        ]

        legend_text = """
ELEC = Blue  
BD = Orange  
E85 = Purple  
LPG = Green  
CNG = Red  
LNG = Cyan  
HY = Pink  
"""
        st.caption(legend_text)

        scatter_layer = pdk.Layer(
            "ScatterplotLayer",
            data=df_map,
            get_position="[longitude, latitude]",
            get_color="color",
            get_radius=80,
            radius_min_pixels=1,
            radius_max_pixels=10,
            pickable=True,
            auto_highlight=True,
        )

        st.pydeck_chart(
            pdk.Deck(
                map_style=None,
                initial_view_state=pdk.ViewState(
                    latitude=avg_lat,
                    longitude=avg_lon,
                    zoom=8,
                    pitch=40,
                ),
                layers=[scatter_layer],
                tooltip={
                    "text": "📍 {station_name}\nCity: {city}\nFuel: {fuel_type_code}\nAccess: {access_code}"
                },
            )
        )

    st.markdown("---")

    st.header("Query 3: 🚦 Public vs Private Stations for Selected Fuel Type")

    df_access = filter_stations(df, fuel_filter=selected_fuel_q3)
    access_count = df_access.groupby("access_code").size().reset_index(name="count")

    if access_count.empty:
        st.warning(f"No stations found for fuel type {selected_fuel_q3}.")
    else:
        left, center, right = st.columns([1, 3, 1])
        with center:
            fig2, ax2 = plt.subplots(figsize=(5, 3.5))
            ax2.pie(
                access_count["count"],
                labels=access_count["access_code"],
                autopct="%1.1f%%",
                startangle=90,
                textprops={"fontsize": 9}
            )
            ax2.set_title(f"Accessibility Breakdown for {selected_fuel_q3}", fontsize=14)
            ax2.axis("equal")
            st.pyplot(fig2)

    st.markdown("---")

    st.header("Bonus: City vs Fuel Type Pivot Table")

    pivot_df = build_city_fuel_pivot(df)
    st.dataframe(pivot_df)


if __name__ == "__main__":
    main()
