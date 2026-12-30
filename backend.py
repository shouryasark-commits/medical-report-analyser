import re
import pandas as pd
import os
from datetime import datetime
import extraction as patil 
import matplotlib.pyplot as plt

def extract_report_date(raw_text):
    # Regex patterns for DD/MM/YYYY, DD-MM-YYYY, or DD-MMM-YYYY
    date_patterns = [
        r"(\d{1,2}[/-]\d{1,2}[/-]\d{4})", 
        r"(\d{1,2}[/-][A-Za-z]{3}[/-]\d{4})"
        # 25-May-2026, 1/Oct/2026 date formats
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, raw_text)

        if match:
            date_str = match.group(1).replace('/', '-')
            try:
                # Standardize to YYYY-MM-DD for proper sorting in record.csv
                return datetime.strptime(date_str, "%d-%m-%Y").strftime("%Y-%m-%d")
            
            except ValueError:
                try:
                    # trying to read "25-May-2026" formats and converting to "2026-05-25" format
                    return datetime.strptime(date_str, "%d-%b-%Y").strftime("%Y-%m-%d")
                except ValueError:
                    continue
                    
    # Fallback to current date if no date is found in text
    return datetime.now().strftime("%Y-%m-%d")

def extract_gender(raw_text):
    """
    Extracts gender from the raw text using regex patterns.
    Returns "Male", "Female", or "Unknown".
    """
    # Common patterns for gender
    gender_patterns = [
        # Robust pattern to capture gender after labels, handles cross-line OCR issues
        r"(?:Gender|Sex|Age|Patient)\s*[:/]?\s*.*?\b(Male|Female|M|F|Boy|Girl)\b",
        # Specific fallback for the slash format: ".../MALE" or ".../ F"
        r"/\s*(Male|Female|M|F|Boy|Girl)\b",
        # Last resort: Any standalone Male/Female word
        r"\b(Male|Female|Boy|Girl)\b"
    ]
    for pattern in gender_patterns:
        # Layout extraction can separate labels and values across lines
        match = re.search(pattern, raw_text, re.IGNORECASE | re.DOTALL)
        if match:
            gender_found = match.group(1).upper()
            if gender_found.startswith('M') or gender_found == 'BOY':
                return "Male"
            elif gender_found.startswith('F') or gender_found == 'GIRL':
                return "Female"
    return "Unknown"

def extract_values_with_regex(raw_text, report_date, filename): # Modified to accept report_date and filename
    df_standards = pd.read_csv('standards.csv')
    # Create a case-insensitive lookup dictionary for reference ranges
    lookup = {k.lower(): v for k, v in df_standards.set_index('Parameter')[['Min_Value', 'Max_Value']].to_dict('index').items()}
    # {'glucose (fasting)': {'Min_Value': 70.0, 'Max_Value': 100.0}, 
    # 'hemoglobin (male)': {'Min_Value': 13.5, 'Max_Value': 17.5}, 
    # 'hemoglobin (female)': {'Min_Value': 12.0, 'Max_Value': 16.0}, 
    # 'wbc': {'Min_Value': 4500.0, 'Max_Value': 11000.0}, 
    # 'platelets': {'Min_Value': 150000.0, 'Max_Value': 450000.0}, 
    # 'total cholesterol': {'Min_Value': 0.0, 'Max_Value': 199.0}, 
    # 'creatinine (male)': {'Min_Value': 0.7, 'Max_Value': 1.3},
    #  'creatinine (female)': {'Min_Value': 0.6, 'Max_Value': 1.1}, 
    # 'sodium': {'Min_Value': 136.0, 'Max_Value': 145.0},
    #  'potassium': {'Min_Value': 3.5, 'Max_Value': 5.0}, 
    # 'calcium': {'Min_Value': 8.5, 'Max_Value': 10.2}, 
    # 'albumin': {'Min_Value': 3.5, 'Max_Value': 5.5}, 
    # 'alt': {'Min_Value': 0.0, 'Max_Value': 35.0}, 
    # 'ast': {'Min_Value': 0.0, 'Max_Value': 35.0}, 
    # 'eosinophils': {'Min_Value': 2.0, 'Max_Value': 6.0}}

    # Dynamically derive parameters from standards.csv instead of hardcoding.
    # We remove parenthetical info (like 'Male' or 'Fasting') to create a base search term.
    all_standard_params = df_standards['Parameter'].unique().tolist()
    core_parameters = sorted(list(set([re.sub(r"\s*\(.*\)", "", p).strip() for p in all_standard_params])), 
                            key=len, reverse=True)

    record_path = 'record.csv'

    # It checks whether the given path points to an existing file (not a directory).
    # Returns True if the file exists, False otherwise.
    file_exists = os.path.isfile(record_path)
    
    # Extract gender once per report
    patient_gender = extract_gender(raw_text)
    
    # Load existing records for deduplication and update logic (Upsert)
    if file_exists and os.path.getsize(record_path) > 0:
        df = pd.read_csv(record_path, dtype={'Parameter': str, 'Filename': str})
    else:
        df = pd.DataFrame(columns=['Filename', 'Date', 'Parameter', 'Value', 'Status', 'User', 'FilePath', 'Gender'])

    # ---------------------------------------------------------------------------------------
    # core_parameters=['Total Cholesterol', 'Eosinophils', 'Creatinine', 'Hemoglobin', 
    #                  'Platelets', 'Potassium', 'Calcium', 'Glucose', 'Albumin', 
    #                  'Sodium', 'WBC', 'AST', 'ALT']

    # Beginning for loop to loop over core_parameters
    for param in (core_parameters):
        
        root_word = re.escape(param.rstrip('s')) 
        
        current_lookup_key = param
        # current_lookup_key="Total Cholesterol"
        
        # --------------------------------------------------------------------------------------------------------
        # Build potential specific keys based on gender and (Fasting)
        
        potential_specific_keys = []

        # patient_gender="Female"
        if patient_gender != "Unknown":
            if param.lower() in ["hemoglobin","creatinine"]:
                potential_specific_keys.append(f"{param} ({patient_gender})")
            # potential_specific_keys=[" (Female)"]

        # param.lower()="total cholesterol"
        if param.lower() == "glucose": # Only add (Fasting) as a potential key if the base param is Glucose
            potential_specific_keys.append(f"{param} (Fasting)")
        
        # Check if any of the specific keys exist in standards.csv

        found_specific_key_in_standards = False
        # boolean value, either true or false, if true, it is found in lookup, else false if not found
        

        for pk in potential_specific_keys:
            # pk="Total Cholesterol (Female)"
            if pk.lower() in lookup:
                # pk.lower()="total cholesterol".

                current_lookup_key = pk # current_lookup_key="Total Cholesterol"

                found_specific_key_in_standards = True # turned true

                break
        
        # If no specific key was found, but the base param itself is in standards.csv, use that.

        # will not get executed for "Total Cholesterol"
        if not found_specific_key_in_standards and param.lower() in lookup:
            current_lookup_key = param
        # ----------------------------------------------------------------------------------------------------
        # start of condition checking 
        # current_lookup_key = "Total Cholesterol"

        if "hemoglobin" in current_lookup_key.lower():
            # pattern = r"(?<!Glycated\s)(?:Ha?emoglobin(?:\s*\(?\s*Hb\s*\)?\s*)?|Hb)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+\.?\d+)"
            pattern = r"(?<!Glycated\s)(?:Ha?emoglobin(?:\s?\(Hb\))?|Hb)[\s\w\.\(\)]{0,60}?\s*(\d+[\.\,]?\d+)"
            # pattern = r"(?:Ha?emoglobin(?:\s*\(?\s*Hb\s*\)?\s*)?|Hb)\s*[:/-]?\s*(\d+(?:[.,]\d+)?)"
            # pattern = r"(?:\s*Ha?emoglobin\s*\(\s*Hb\s*\)\s*|Hb|ha?emoglobin)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+(?:[.,]\d+)?)"
            # pattern = r"(?:Ha?emoglobin(?:\s*\(\s*Hb\s*\))?|Hb)\s*[:/-]?\s*(\d+(?:[.,]\d+)?)"
            # pattern = r"(?:\s*Hae?moglobin\s*\(Hb\)|Hb|Hae?moglobin)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+\.?\d+)"
            match = re.search(pattern, raw_text, re.IGNORECASE)

        elif current_lookup_key.lower() == "glucose (fasting)":
            # Support for variations like "Glucose (Fasting)", "Glucose Fasting", "Fasting Plasma Glucose", and "Fasting Glucose"
            # Parentheses are now optional, and it handles extra spaces or capitalization via re.IGNORECASE
            pattern = r"(?:Glucose\s*\(?\s*Fasting\s*\)?|Fasting\s+(?:Plasma\s+)?Glucose)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+\.?\d+)"
            match = re.search(pattern, raw_text, re.IGNORECASE)

        elif "creatinine" in param.lower() or "creatine" in param.lower():
            pattern = r"Creatin(?:ine)?[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+\.?\d+)"
            match = re.search(pattern, raw_text, re.IGNORECASE)

        elif current_lookup_key.lower() == "total cholesterol":
            # Comprehensive regex for various "Total Cholesterol" spellings and abbreviations
            # all possible ways labs might write “Total Cholesterol”:

            # "Total Cholesterol"

            # TotalCholesterol

            # "Cholesterol - Total" or "Cholesterol – Total"

            # "Serum Cholesterol"

            # "Blood Cholesterol (Total)"

            # "TC"

            # "Cholesterol (TC)"

            # "Cholesterol, Total"

            # "Total Serum Cholesterol"

            # "Cholesterol (Total Value)"

            pattern = r"(?:Total\s*Cholesterol|Cholesterol\s*[-–]?\s*Total|Serum\s*Cholesterol|Blood\s*Cholesterol\s*\(Total\)|TC|Cholesterol\s*\(TC\)|Cholesterol,\s*Total|Total\s*Serum\s*Cholesterol|Cholesterol\s*\(Total\s*Value\))[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+\.?\d+)"

            # raw_text is the messy text of the blood report
            # while matching ignore the case of the raw_text
            match = re.search(pattern, raw_text, re.IGNORECASE)

        elif "eosinophils" in current_lookup_key.lower():
            pattern=r"(?:eosinophils)[\s\w\.\(\)/]{0,60}?[:,/-]?\s*(\d+(\.?\d+)?)"
            match=re.search(pattern,raw_text,re.IGNORECASE)
        
        elif "wbc" in current_lookup_key.lower():
            # pattern = r"(?:WBCs?|(?:Total)?(?:\s*WBC\s*Count)?|Total White Blood Cells? Count|Total WBC's Count|(?:Total) WBCs Count|(?:Total)? Leucocytes? \(WBC\) Counts?|(?:Total)? Leukocytes? \(WBC\) Count|Absolute WBC Count|WBC Total|Total WBCs?)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+([\.\,]\d+)?)"
            pattern = r"(?:WBCs?|WBC Count|Total WBC Count|Total White Blood Cell(?:s)? Count|Total WBC's Count|Total WBCs Count|Total Leucocytes? \(WBC\) Count|Absolute WBC Count|WBC Total)[\s\w\.\(\)/%-]{0,60}?[:/-]?\s*(\d+(?:[.,]\d+)?)"
            match=re.search(pattern,raw_text,re.IGNORECASE)

        
        else:
            # not true for "Total Cholesterol"
            pattern = rf"\b{root_word}s?\b[\s\w\.\(\)/%-]{{0,40}}?[:/-]?\s*(\d+\.?\d+)"
            match = re.search(pattern, raw_text, re.IGNORECASE)
        
        # 'wbc': {'Min_Value': 4500.0, 'Max_Value': 11000.0}

        if match:
            if "," in match.group(1):
                clean=match.group(1).replace(",","")
                val=float(clean)
            else:
                val = float(match.group(1))
            # val=85.0

            # Auto-scale Platelets and WBC if reported in thousands (e.g., 167 -> 167000 or 6.53 -> 6530)
            if param.lower() == "platelets" and val < 1000:
                val *= 1000
            elif param.lower() == "wbc" and val < 100:
                val *= 1000
                
            status = "Normal"
            # status="Normal"
            
            if current_lookup_key and current_lookup_key.lower() in lookup:
                min_v = lookup[current_lookup_key.lower()]['Min_Value']
                max_v = lookup[current_lookup_key.lower()]['Max_Value']
                status = "LOW" if val < min_v else ("HIGH" if val > max_v else "Normal")
                
            # Determine the exact parameter name as it appears (or should appear) in the CSV
            target_param_name = f"{param} (Fasting)" if param.lower() == "glucose" else param

            # Logic to update existing rows or append new ones 
            # Use the standardized target_param_name for the deduplication check
            mask = (df['Filename'].str.lower() == filename.lower()) & \
                   (df['Date'] == report_date) & \
                   (df['Parameter'].str.lower() == target_param_name.lower())
            
            if mask.any():
                # Update Value, Status, and Gender for existing record to fix "Unknown" persistence
                df.loc[mask, ['Value', 'Status', 'Gender']] = [val, status, patient_gender]

            else:
                # Append new entry
                new_row = {
                    'Filename': filename, 'Date': report_date, 'Parameter': target_param_name,
                    'Value': val, 'Status': status, 'User': "", 'FilePath': "", 'Gender': patient_gender
                }

                # df = pd.DataFrame(columns=['Filename', 'Date', 'Parameter', 'Value', 'Status', 'User', 'FilePath', 'Gender'])
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    
    # Finalize by saving the entire dataframe back to CSV
    df.to_csv(record_path, index=False)
    return patient_gender

def evaluate_clinical_rules(extracted_vitals):
    """
    Refactored Tiered Logic System for clinical suspicious and specialist recommendations.
    Returns a list of dictionaries: [{"suspicion": str, "specialist": str, "note": str}]
    """
    # Normalization and Helper Setup
    v = {k.lower(): v.upper() for k, v in extracted_vitals.items()}
    def find_p(name): return [k for k in extracted_vitals.keys() if name.lower() in k.lower()]
    def is_ab(name, status="HIGH"): return any(v[k.lower()] == status for k in find_p(name))

    alerts = []
    matched_syndrome = False

    # --- TIER 1: Multi-Parameter Syndromes ---
    # Renal (Kidney) Impairment
    if is_ab("creatinine", "HIGH") and is_ab("potassium", "HIGH"):
        matched_syndrome = True
        alerts.append({
            "suspicion": "Renal (Kidney) Impairment",
            "specialist": "Nephrologist",
            "note": f"Triggered by co-occurrence of elevated {', '.join(find_p('Creatinine'))} and {', '.join(find_p('Potassium'))}."
        })

    # Hepatic (Liver) Stress/Injury
    if is_ab("alt", "HIGH") and is_ab("ast", "HIGH"):
        matched_syndrome = True
        liver_params = find_p("alt") + find_p("ast")
        if is_ab("albumin", "LOW"): liver_params += find_p("albumin")
        alerts.append({
            "suspicion": "Hepatic (Liver) Stress/Injury",
            "specialist": "Hepatologist or Gastroenterologist",
            "note": f"Detected elevated liver enzymes: {', '.join(liver_params)}."
        })

    # Anemia / Severe Hematological Concern
    if is_ab("hemoglobin", "LOW") and is_ab("platelet", "LOW"):
        matched_syndrome = True
        alerts.append({
            "suspicion": "Anemia / Severe Hematological Concern",
            "specialist": "Hematologist",
            "note": f"Triggered by combined low {', '.join(find_p('Hemoglobin'))} and {', '.join(find_p('Platelet'))}."
        })

    # Diabetic Risk / Metabolic Syndrome
    if is_ab("glucose", "HIGH") and is_ab("cholesterol", "HIGH"):
        matched_syndrome = True
        alerts.append({
            "suspicion": "Diabetic Risk / Metabolic Syndrome",
            "specialist": "Endocrinologist",
            "note": f"Found elevated {', '.join(find_p('Glucose'))} and {', '.join(find_p('Cholesterol'))}."
        })

    # --- Specific Individual Fallbacks for "Expected Diagnosis|Recommended Specialist" section ---------
    if not matched_syndrome:
        if is_ab("glucose", "HIGH"):
            alerts.append({
                "suspicion": "Hyperglycemia (High Blood Sugar)",
                "specialist": "Endocrinologist / General Physician",
                "note": f"Standalone elevation in {', '.join(find_p('Glucose'))}."
            })
        
        if is_ab("hemoglobin", "LOW"):
            alerts.append({
                "suspicion": "Suspected Anemia",
                "specialist": "Hematologist / General Physician",
                "note": f"Identified low {', '.join(find_p('Hemoglobin'))} levels."
            })

        if is_ab("cholesterol", "HIGH"):
            alerts.append({
                "suspicion": "Hypercholesterolemia (High Lipids)",
                "specialist": "Cardiologist / General Physician",
                "note": f"Elevated {', '.join(find_p('Cholesterol'))} requires lipid management."
            })

        if is_ab("creatinine", "HIGH"):
            alerts.append({
                "suspicion": "Elevated Renal Markers",
                "specialist": "Nephrologist / General Physician",
                "note": f"Standalone high {', '.join(find_p('Creatinine'))} detected."
            })

    # --- TIER 3: Baseline Variance Catch-All ------------------------------------------------------------
    if not alerts:
        abnormal = [k for k, val in extracted_vitals.items() if val in ["HIGH", "LOW"]]
        if abnormal:
            alerts.append({
                "suspicion": "Isolated Parameter Variance",
                "specialist": "General Physician",
                "note": f"Uncategorized anomalies detected in: {', '.join(abnormal)}."
            })

    return alerts or [{
        "suspicion": "No Significant Abnormalities Detected",
        "specialist": "General Physician",
        "note": "All processed parameters are within standard reference ranges."
    }]

def process_multiple_reports(filenames):
    """Loops through specified files in record.csv and runs clinical rules."""
    results = {}
    if not os.path.exists('record.csv'): return results
    df = pd.read_csv('record.csv')
    for filename in filenames:
        file_data = df[df['Filename'] == filename]
        vitals_dict = dict(zip(file_data['Parameter'], file_data['Status']))
        results[filename] = evaluate_clinical_rules(vitals_dict)
    return results
