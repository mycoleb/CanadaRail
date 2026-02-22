import pandas as pd
import requests
import io
import zipfile
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def get_live_rail_data():
    # Table 23-10-0216-01: Railway carloadings, total tonnage
    table_id = "23100216"
    api_url = f"https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{table_id}/en"
    
    print("Fetching the latest data from Statistics Canada...")
    response = requests.get(api_url).json()
    
    if response['status'] == 'SUCCESS':
        # Download the actual CSV zip file
        csv_url = response['object']
        print(f"Downloading from: {csv_url}")
        r = requests.get(csv_url)
        
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            with z.open(f"{table_id}.csv") as f:
                df = pd.read_csv(f, low_memory=False)
                return df
    return None

# Load and clean
df = get_live_rail_data()

if df is not None:
    # Filter for 'Total traffic carried' to see the full pulse
    # GEO: 'Western division' and 'Eastern division' (representing the two main corridors)
    mask = (df['Railway carloading components'] == 'Total traffic carried') & \
           (df['GEO'].isin(['Western division', 'Eastern division']))
    
    df_plot = df[mask].copy()
    
    if len(df_plot) > 0:
        df_plot['REF_DATE'] = pd.to_datetime(df_plot['REF_DATE'])
        
        # Sort for time-series and get last 4 years (48 months if monthly data)
        df_plot = df_plot.sort_values('REF_DATE').tail(48)
        
        # Print some info about the data
        print(f"\nData range: {df_plot['REF_DATE'].min()} to {df_plot['REF_DATE'].max()}")
        print(f"Total rows: {len(df_plot)}")
        
        # Create subplot: 1 map + 1 time series
        fig = make_subplots(
            rows=2, cols=1,
            row_heights=[0.6, 0.4],
            vertical_spacing=0.08,
            subplot_titles=(
                "<b>Canadian Rail Freight Corridors</b>", 
                "<b>Monthly Freight Volume (Last 48 Months)</b>"
            ),
            specs=[
                [{"type": "geo"}],
                [{"type": "scatter"}]
            ]
        )
        
        # ===== MAP SECTION (Top) =====
        # Define the rail corridor waypoints
        # Western division corridor (BC to Prairies/Ontario)
        western_coords = [
            (-123.1207, 49.2827),  # Vancouver, BC
            (-114.0719, 51.0447),  # Calgary, AB
            (-106.6348, 52.1332),  # Saskatoon, SK
            (-97.1384, 49.8951),   # Winnipeg, MB
            (-89.2470, 48.3809),   # Thunder Bay, ON
            (-79.3832, 43.6532)    # Toronto, ON
        ]
        
        # Eastern division corridor (Ontario through Quebec to Maritimes)
        eastern_coords = [
            (-79.3832, 43.6532),   # Toronto, ON
            (-75.6972, 45.4215),   # Ottawa, ON
            (-73.5674, 45.5088),   # Montreal, QC
            (-71.2089, 46.8139),   # Quebec City, QC
            (-66.0586, 45.2788),   # Fredericton, NB
            (-63.5752, 44.6488),   # Halifax, NS
        ]
        
        # Add Western division rail corridor
        fig.add_trace(
            go.Scattergeo(
                lon=[coord[0] for coord in western_coords],
                lat=[coord[1] for coord in western_coords],
                mode='lines+markers',
                name='Western Division Corridor',
                line=dict(color='#FF6B6B', width=4),
                marker=dict(size=8, color='#FF6B6B', symbol='circle'),
                text=['Vancouver', 'Calgary', 'Saskatoon', 'Winnipeg', 'Thunder Bay', 'Toronto'],
                hoverinfo='text+name',
                showlegend=True,
                geo='geo'
            ),
            row=1, col=1
        )
        
        # Add Eastern division rail corridor
        fig.add_trace(
            go.Scattergeo(
                lon=[coord[0] for coord in eastern_coords],
                lat=[coord[1] for coord in eastern_coords],
                mode='lines+markers',
                name='Eastern Division Corridor',
                line=dict(color='#4ECDC4', width=4),
                marker=dict(size=8, color='#4ECDC4', symbol='circle'),
                text=['Toronto', 'Ottawa', 'Montreal', 'Quebec City', 'Fredericton', 'Halifax'],
                hoverinfo='text+name',
                showlegend=True,
                geo='geo'
            ),
            row=1, col=1
        )
        
        # Add city labels
        all_cities = [
            ('Vancouver', -123.1207, 49.2827),
            ('Calgary', -114.0719, 51.0447),
            ('Saskatoon', -106.6348, 52.1332),
            ('Winnipeg', -97.1384, 49.8951),
            ('Thunder Bay', -89.2470, 48.3809),
            ('Toronto', -79.3832, 43.6532),
            ('Ottawa', -75.6972, 45.4215),
            ('Montreal', -73.5674, 45.5088),
            ('Quebec City', -71.2089, 46.8139),
            ('Fredericton', -66.0586, 45.2788),
            ('Halifax', -63.5752, 44.6488)
        ]
        
        for city, lon, lat in all_cities:
            fig.add_trace(
                go.Scattergeo(
                    lon=[lon],
                    lat=[lat],
                    mode='markers+text',
                    name=city,
                    marker=dict(size=8, color='gold', symbol='star'),
                    text=[city],
                    textposition='top center',
                    textfont=dict(size=9, color='white'),
                    showlegend=False,
                    hoverinfo='text',
                    geo='geo'
                ),
                row=1, col=1
            )
        
        # ===== TIME SERIES SECTION (Bottom) =====
        for division, color in [('Western division', '#FF6B6B'), ('Eastern division', '#4ECDC4')]:
            subset = df_plot[df_plot['GEO'] == division].sort_values('REF_DATE')
            if not subset.empty:
                display_name = 'Western Division' if division == 'Western division' else 'Eastern Division'
                fig.add_trace(
                    go.Scatter(
                        x=subset['REF_DATE'], 
                        y=subset['VALUE'],
                        name=f"{display_name}",
                        mode='lines+markers',
                        line=dict(color=color, width=3),
                        marker=dict(size=6),
                        hovertemplate='<b>%{x|%b %Y}</b><br>Volume: %{y:,.0f} tonnes<extra></extra>'
                    ),
                    row=2, col=1
                )
        
        # Update layout for both sections
        fig.update_layout(
            title=dict(
                text="<b>Canadian Rail Freight Analysis</b><br>Geographic Corridors & Monthly Volumes | Source: StatCan Table 23-10-0216-01",
                font=dict(size=18)
            ),
            template="plotly_dark",
            hovermode="x unified",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5,
                bgcolor='rgba(0,0,0,0.5)'
            ),
            height=900
        )
        
        # Update geo map properties
        fig.update_geos(
            scope='north america',
            showland=True,
            landcolor='#1E3A5F',
            coastlinecolor='#2E4057',
            showocean=True,
            oceancolor='#0B1A2A',
            showcountries=True,
            countrycolor='#2E4057',
            showsubunits=True,
            subunitcolor='#2E4057',
            projection_type='conic conformal',
            center=dict(lon=-85, lat=52),
            lonaxis_range=[-140, -55],
            lataxis_range=[40, 70],
            geo=dict(row=1, col=1)
        )
        
        # Update x-axis for time series
        fig.update_xaxes(
            title_text="Date",
            rangeslider_visible=True,
            row=2, col=1
        )
        
        # Update y-axis for time series
        fig.update_yaxes(
            title_text="Metric Tonnes",
            tickformat=",.0f",
            row=2, col=1
        )
        
        # Add annotations with summary statistics
        latest_date = df_plot['REF_DATE'].max()
        western_latest = df_plot[df_plot['GEO'] == 'Western division']['VALUE'].iloc[-1]
        eastern_latest = df_plot[df_plot['GEO'] == 'Eastern division']['VALUE'].iloc[-1]
        western_avg = df_plot[df_plot['GEO'] == 'Western division']['VALUE'].mean()
        eastern_avg = df_plot[df_plot['GEO'] == 'Eastern division']['VALUE'].mean()
        
        stats_text = (
            f"📊 Latest Data ({latest_date.strftime('%B %Y')}):<br>"
            f"• Western Division: {western_latest:,.0f} tonnes<br>"
            f"• Eastern Division: {eastern_latest:,.0f} tonnes<br><br>"
            f"📈 48-Month Averages:<br>"
            f"• Western Division: {western_avg:,.0f} tonnes<br>"
            f"• Eastern Division: {eastern_avg:,.0f} tonnes"
        )
        
        fig.add_annotation(
            x=0.02,
            y=0.98,
            xref='paper',
            yref='paper',
            text=stats_text,
            showarrow=False,
            font=dict(size=11, color='white'),
            bgcolor='rgba(0,0,0,0.7)',
            bordercolor='#4ECDC4',
            borderwidth=1,
            borderpad=4,
            align='left'
        )
        
        fig.show()
        
        # Show detailed statistics in console
        print("\n" + "="*70)
        print("CANADIAN RAIL FREIGHT ANALYSIS")
        print("="*70)
        
        print("\n📊 MONTHLY VOLUME STATISTICS (Last 48 Months):")
        for division in ['Western division', 'Eastern division']:
            subset = df_plot[df_plot['GEO'] == division]
            if not subset.empty:
                display_name = 'Western Division' if division == 'Western division' else 'Eastern Division'
                print(f"\n{display_name}:")
                print(f"  Average monthly tonnage: {subset['VALUE'].mean():,.0f} tonnes")
                print(f"  Current tonnage: {subset['VALUE'].iloc[-1]:,.0f} tonnes")
                print(f"  Min: {subset['VALUE'].min():,.0f} tonnes")
                print(f"  Max: {subset['VALUE'].max():,.0f} tonnes")
                print(f"  Trend: {(subset['VALUE'].iloc[-1] / subset['VALUE'].iloc[0] - 1) * 100:+.1f}% over period")
        
        print("\n" + "="*70)
        print("🗺️  CORRIDOR INFORMATION:")
        print("="*70)
        print("\nWestern Division Corridor (BC to Ontario):")
        print("  Route: Vancouver → Calgary → Saskatoon → Winnipeg → Thunder Bay → Toronto")
        print("  Length: ~4,400 km")
        
        print("\nEastern Division Corridor (Ontario to Maritimes):")
        print("  Route: Toronto → Ottawa → Montreal → Quebec City → Fredericton → Halifax")
        print("  Length: ~1,500 km")
        
        print("\n" + "="*70)
        print("Note: Western division represents freight from BC through the Prairies to Ontario,")
        print("while Eastern division represents freight from Ontario through Quebec to the Maritimes.")
        print("These two corridors handle the majority of Canada's rail freight traffic.")
        print("="*70)
        
    else:
        print("No data found for 'Total traffic carried' in Western/Eastern divisions")
        print("\nAvailable 'Railway carloading components' values:")
        print(df['Railway carloading components'].unique()[:20])
        print("\nAvailable GEO values:")
        print(df['GEO'].unique())
else:
    print("Failed to retrieve live data.")