from django.shortcuts import render
from django.http import HttpResponse
from .matching_logic import extract_key_value_pair,hybrid_similarity,excel_data,map_rows
import pandas as pd

# Create your views here.

import os
import pandas as pd
from django.http import HttpResponse
from django.shortcuts import render
from django.conf import settings

RESULT_FILE = os.path.join(settings.BASE_DIR, "processed_result.xlsx")

def home(request):
    df1_html = None

    if request.method == "POST":
        semantic_weight = int(request.POST.get("semantic_weight"))
        fuzzy_weight = int(request.POST.get("fuzzy_weight"))
        threshold = float(request.POST.get("threshold"))
        pdf_file = request.FILES.get("pdf_file")

        pdf_path = os.path.join(settings.MEDIA_ROOT, pdf_file.name)
        with open(pdf_path, "wb+") as dest:
            for chunk in pdf_file.chunks():
                dest.write(chunk)

        data_from_pdf = extract_key_value_pair(pdf_path)
        Invoice_number = data_from_pdf['InvoiceId']
        table_data = data_from_pdf['Invoice items:']

        list_data = [v for k, v in table_data.items()]
        df1 = pd.DataFrame(list_data)
        df2 = excel_data(Invoice_number)

        df1_, df2_ = map_rows(df1, df2, fuzzy_weight, semantic_weight, threshold=threshold)

        df1_.to_excel(RESULT_FILE, index=False)
        df1_ = df1_.rename(columns={
                "item_description": "description",
                "item_quantity": "quantity",
                "item_description_excel": "description_excel"
                })
        # Example column groups
        invoice_cols = ["amount", "description", "quantity", "product_code", "tax_rate", "unit", "unit_price"]
        grn_cols = ["quantity_excel", "description_excel", "unit_price_excel", "amount_excel"]

        # Build MultiIndex for columns
        new_cols = []
        for col in df1_.columns:
            if col in invoice_cols:
                new_cols.append(("Invoice Data", col))
            elif col in grn_cols:
                new_cols.append(("GRN Data", col))
            else:
                new_cols.append(("", col))  # fallback for extras

        df1.columns = pd.MultiIndex.from_tuples(new_cols)
        df1_html = df1.to_html(classes="custom-table", index=False, border=0, escape=False)

    elif request.GET.get("previous"):  # only load if user clicks "previous"
        if os.path.exists(RESULT_FILE):
            df_prev = pd.read_excel(RESULT_FILE)
            df_prev = df_prev.rename(columns={
                    "item_description": "description",
                    "item_quantity": "quantity",
                    "item_description_excel": "description_excel"
                    })
            # Example column groups
            invoice_cols = ["amount", "description", "quantity", "product_code", "tax_rate", "unit", "unit_price"]
            grn_cols = ["quantity_excel", "description_excel", "unit_price_excel", "amount_excel"]
            new_cols = []
            for col in df_prev.columns:
                if col in invoice_cols:
                    new_cols.append(("Invoice Data", col))
                elif col in grn_cols:
                    new_cols.append(("GRN Data", col))
                else:
                    new_cols.append(("", col))  # fallback for extras

            df_prev.columns = pd.MultiIndex.from_tuples(new_cols)
            df1_html = df_prev.to_html(classes="custom-table", index=False, border=0, escape=False)
        else:
            df1_html = "<p>No previous result found.</p>"

    # if normal reload → df1_html stays None → only form shown
    return render(request, "home.html", {"df1_html": df1_html})

