from rapidfuzz import fuzz
from sentence_transformers import SentenceTransformer, util
import requests
from pprint import pprint
import pandas as pd

def extract_key_value_pair(file_path):
    
    url = "https://ngtechocr.azurewebsites.net/process-pdf"
    
    # Sample user credentials and PDF file path 
    user_id = "BC_User1"
    password = "1234@India"
   
    pdf_file_path = rf"{file_path}"
    App = 'WFS'
    # Prepare the request with the user credentials and PDF file
    files = {'pdf_file': open(pdf_file_path, 'rb')}
    data = {'user_id': user_id, 'password': password, 'App':App}

    # Make the POST request
    response = requests.post(url, files=files, data=data)
    
    response = response.json()
    if response:
        data = response['result']
    # pprint(response)
    # pprint(response)
    return data



# Load sentence transformer model (better semantic understanding)
model = SentenceTransformer('all-mpnet-base-v2')

def hybrid_similarity(text1, text2, fuzzy_weight=0.5, semantic_weight=0.5):
    """Combine fuzzy matching & semantic similarity."""
    # Fuzzy similarity (0–100 → 0–1)
    fuzzy_score = fuzz.token_sort_ratio(text1, text2) / 100.0

    # Semantic similarity (cosine: -1..1 → 0..1)
    emb1 = model.encode(text1, convert_to_tensor=True)
    emb2 = model.encode(text2, convert_to_tensor=True)
    semantic_score = util.cos_sim(emb1, emb2).item()
    semantic_score = (semantic_score + 1) / 2

    return (fuzzy_weight * fuzzy_score) + (semantic_weight * semantic_score)

def map_rows(df1, df2,fuzzy_weight, semantic_weight, threshold=0.6):
    # Add 'status' column in df2
    df2 = df2.copy()
    df2['status'] = 'not matched'

    # Columns to extract when matched
    columns_to_copy = {
        'Quantity': 'quantity_excel',
        'Item Description': 'item_description_excel',
        'Unit Price': 'unit_price_excel',
        'Total (LC)': 'amount_excel'
    }

    # Add empty columns in df1
    for _, new_col in columns_to_copy.items():
        df1[new_col] = None

    # Mapping process
    for idx1, row1 in df1.iterrows():
        desc1 = str(row1['item_description']).lower()
        best_matches = []

        # Consider only unmatched rows from df2
        df2_unmatched = df2[df2['status'] == 'not matched']

        # Compute similarity for each potential match
        for idx2, row2 in df2_unmatched.iterrows():
            desc2 = str(row2['Item Description']).lower()
            score = hybrid_similarity(desc1, desc2, fuzzy_weight, semantic_weight)
            best_matches.append((idx2, score))

        # Sort by description similarity (highest first)
        best_matches.sort(key=lambda x: x[1], reverse=True)

        matched = False
        for idx2, score in best_matches:
            if score < threshold:
                break  # Remaining matches are too weak

            row2 = df2.loc[idx2]

            # Determine which numeric columns to compare
            numeric_columns = [
                ('unit_price', 'Unit Price'),   
            ]

            numeric_match = True
            for col1, col2 in numeric_columns:
                if col1 in df1.columns and col2 in df2.columns:
                    val1 = row1[col1]
                    val2 = row2[col2]

                    # Compare only if both non-null
                    if pd.notna(val1) and pd.notna(val2):
                        if abs(float(val1) - float(val2)) > 1:
                            numeric_match = False
                            break

            if numeric_match:
                # Copy matched columns to df1
                for col2, new_col in columns_to_copy.items():
                    if col2 in row2:
                        df1.at[idx1, new_col] = row2[col2]

                # Mark this df2 row as matched
                df2.at[idx2, 'status'] = f'match {idx1}'
                matched = True
                break

        if not matched:
            # Leave the newly added columns as None
            pass

    return df1, df2

def excel_data(invoice_number):
    invoice_number = str(invoice_number)
    excel_path = r"C:\Users\User\Downloads\miro_grn data\grpo_report1.xlsx"
    df_excel = pd.read_excel(excel_path)
    df_excel = df_excel[['Invoice Number', 'Date', 'Item Description', 'Quantity', 'Unit Price', 'Total (LC)']]
    # Ensure Invoice Number is string and strip spaces
    df_excel['Invoice Number'] = df_excel['Invoice Number'].astype(str).str.strip()
    
    df2 = df_excel[df_excel['Invoice Number'] == invoice_number]
    print(df2)
    return df2