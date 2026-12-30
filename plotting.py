"""Shobhit's part of plotting using matplotlib"""
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
# for a custom legend we need Line2D.
# matplotlib.lines is a module and Line2D is a class
# from module import class 

def generate_medical_plot(parameter_name, focused_files=None):
# parameter_name = "Hemoglobin"
    df = pd.read_csv('record.csv')
    # load patient data from record.csv in df

    df_standards = pd.read_csv('standards.csv')
    # load data from standards.csv in df_standards

    filtered_df = df[df['Parameter'] == parameter_name].copy()
    # store the copied version of df["a particular parameter"] in filtered_df
    # filtering out only those rows of record.csv for the requested parameter and storing it's copied version
    # in filtered_df
    
    # Filter by specific files if requested (ensures graph matches current session focus)
    # focused_files is that parameter that tells us whether to display the trend graphs or not.
    # Let's say some error occurs while processing the report, then there is no point of displaying the graph
    # So, then focused_files  

    if focused_files:
        # checking if focused_files is not None, if not None below code executes
        filtered_df = filtered_df[filtered_df['Filename'].isin(focused_files)]
        # focused_files  = list of file names
        # check Filenames of record.csv is in focused_files
        # filter out only those rows having filesnames in focused_files
        
    if filtered_df.empty:
        return None

    filtered_df['Value'] = pd.to_numeric(filtered_df['Value'], errors='coerce')
    # pd.to_numeric() tries to convert existing values of Value Column of filtered_df 
    # to numeric types like integer, float.
    # Sometimes the column has strings like "12.5", "N/A", "abc".
    # With errors="coerce" → Pandas replaces the invalid value with NaN 
    # (Not a Number, a special placeholder for missing data).
    # “If conversion fails, don’t crash — just mark it as missing (NaN).”  

    filtered_df = filtered_df.dropna(subset=['Value']) 
    # update filtered_df by removing rows in filtered_df where "Value" column has NaN values 
    
    filtered_df['Date'] = pd.to_datetime(filtered_df['Date'])
    # converts the existing "Date" column of filtered_df into "pandas date-time object"
    # pandas datetime objects are of type (datetime64[ns]) = YYYY-MM-DD HH:MM:SS 
    # since we don't have any time info in our blood report, so only the date is stored as YYYY-MM-DD = 2026-06-12 

    filtered_df = filtered_df.sort_values('Date')
    # storing rows according to ascending order of "Date" column in filtered_df so that trend can be
    # shown appropriately

    # Determine the specific standard lookup key to look for in standards.csv
    # lookup_key is the variable to be looked up in standards.csv
    # not to be looked up in record.csv
    lookup_key = parameter_name
    if parameter_name == "Glucose":
        lookup_key = "Glucose (Fasting)"
        
    elif parameter_name == "Hemoglobin" and "Gender" in filtered_df.columns:
        # Get the gender from the most recent record
        gender = filtered_df.iloc[-1]['Gender']
        # stores the gender of the last report in "gender" variable
        if gender in ["Male", "Female"]:
            lookup_key = f"Hemoglobin ({gender})"

    elif parameter_name == "Creatinine" and "Gender" in filtered_df.columns:
        gender = filtered_df.iloc[-1]['Gender']
        # if the user uploads reports for both male and female gender, then the gender of the most recent report
        # i.e the gender of the last report in the last column will be fetched
        # And stored in "gender" variable
        if gender in ["Male", "Female"]:
            lookup_key = f"Creatinine ({gender})"

    # Setup the Figure for Streamlit
    fig, ax = plt.subplots(figsize=(10, 6))
    # plot will be displayed in a 10 x 5 matrix grid area
    
    # Get Standards
    standard_row = df_standards[df_standards['Parameter'] == lookup_key]
    # get rows of standards_csv for a particular parameter and store in standard_row dataframe
    
    if not standard_row.empty:
        min_val = float(standard_row['Min_Value'].values[0])
        # standard_row is a pandas DataFrame
        # standard_row['Min_value'] is a pandas Series.
        # .values converts pandas Series into a numpy array, else plotting a pandas Series will be wrong
        # values[0] gives value stored in numpy array = Min_value for a particular parameter 

        max_val = float(standard_row['Max_Value'].values[0])
        # standard_row is a pandas DataFrame
        # standard_row['Max_value'] is a pandas Series.
        # .values converts pandas Series into a numpy array, else plotting a pandas Series will be wrong
        # values[0] gives value stored in numpy array = Min_value for a particular parameter
        
        # Reference Lines
        ax.axhline(y=min_val, color='blue', linestyle=':', linewidth=2, alpha=0.6, zorder=1)
        # Draws a horizontal line across the entire plot at the y‑position min_val - lower reference range

        ax.axhline(y=max_val, color='blue', linestyle=':', linewidth=2, alpha=0.6, zorder=1)
        # Draws a horizontal line across the entire plot at the y‑position max_val - upper reference range

        ax.fill_between(filtered_df['Date'], min_val, max_val, color='blue', alpha=0.05)
        # Shades the area between min_val and max_val across the x‑axis (dates).
        # filtered_df['Date'] → x‑axis values will be increasing order of Date. 


        # ---------------Apply the 15% Margin Fix for visual clarity--------------------------------------------------------
        # filtered_df is for "record.csv"
        data_min, data_max = filtered_df['Value'].min(), filtered_df['Value'].max()
        # data_min = lowest value for parameter_name of a patient
        # data_max = highest value for parameter_name of a patient

        abs_min, abs_max = min(data_min, min_val), max(data_max, max_val)
        # This ensures the y‑axis covers both the patient’s values and the standard limits.

        margin = (abs_max - abs_min) * 0.15
        # This is extra padding so the plot doesn’t look cramped at the edges.

        ax.set_ylim(bottom=abs_min - margin, top=abs_max + margin)
        # Sets the y‑axis limits explicitly.
        # so, the lowermost y-axis point is "abs_min-margin"
        # so, the topmost y-axis point is "abs_max+margin"
        # so, the range of y-axis points are "abs_min-margin" to "abs_max+margin"

        # Why 15% margin?
        # Without this, matplotlib auto‑scales the y‑axis tightly around the data.
        # That can make reference lines or shaded ranges look cramped or cut off.
        # By adding a 15% margin, the chart looks cleaner, with space for markers, legends, and visual clarity.
        # It also guarantees that both patient values and reference range lines are fully visible with some
        # space above and below.

    # Plot Points with Shobhit's silver line style
    color_map = {'Normal': 'green', 'LOW': 'red', 'HIGH': 'red'}
    # colour_map is a dictionary 

    point_colors = [color_map.get(status, 'white') for status in filtered_df['Status']]
    # point_colours is a list
    # if the given status like "Normal","LOW" and "HIGH" is not present in filtered_df's Status column
    # "white" will be stored in point_colours list

    # filtered_df is for a particular parameter, not all parameters
    ax.plot(filtered_df['Date'], filtered_df['Value'], linestyle='-', color='silver', alpha=0.8, zorder=2)
    # this plots the trend line in silver colour, in --- format 
    # zorder=2 → ensures this line is drawn behind the scatter points 

    # ma'am had asked a question on this before 
    ax.scatter(filtered_df['Date'], filtered_df['Value'], c=point_colors, s=150, edgecolors='black', zorder=3, clip_on=False)
    # Take a particular example for the web's graph
    # zorder=3 → ensures these scatter points is drawn above the trend line 
    # let's say ["LOW", "HIGH", "NORMAL", "LOW"] for "Eosinophils" parameter
    # point_colors = [] for "" parameter
    
    # Custom Legend
    legend_elements = [
        Line2D([0], [0], marker='o', color = "w", label='Normal', markerfacecolor='green', markersize=10, markeredgecolor='black'),
        Line2D([0], [0], marker='o', color = "w", label='Abnormal', markerfacecolor='red', markersize=10, markeredgecolor='black'),
        Line2D([0], [0], color='blue', lw=2, linestyle=':', label='Ref Range')
    ]
    # [0],[0] is a dummy placeholder so that Matplotlib can create a line/marker object 
    # Line2D by default draws both a line and a marker.
    # the default color of the line is blue
    # with color = "w", the line becomes white in colour which becomes hidden in the white background
    # another way to remove the blue line is by = "linestyle = None"

    ax.legend(handles=legend_elements, loc='upper left')
    ax.set_title(f'Trend Analysis: {parameter_name}', fontsize=14, fontweight='bold')
    ax.set_xlabel("Date of Report", fontsize=12, labelpad=10)
    if parameter_name in ["Hemoglobin", "Cholesterol", "Glucose"]:
        ax.set_ylabel(f"{parameter_name} Level", fontsize=12)
    else:
        ax.set_ylabel(f"{parameter_name} Count", fontsize=12)
    
    return fig
