from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ==============================================================================
# BLOCK 1: SETUP FOLDERS AND CREATE SAMPLE DATA
# What this does: Creates organized input/output folders and builds sample
# sales files so you can run and test the script right away.
# ==============================================================================
BASE_DIR = Path(__file__).parent
INPUT_DIR = BASE_DIR / "input_files"
OUTPUT_DIR = BASE_DIR / "output_files"

INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def create_sample_data():
    """Generates two messy sample Excel files if input_files is empty."""
    file_a = INPUT_DIR / "sales_north.xlsx"
    file_b = INPUT_DIR / "sales_south.xlsx"

    if file_a.exists() or file_b.exists():
        return

    df_north = pd.DataFrame({
        "Order_ID": ["1001", "1002", "1002", "1003", None],
        "Client": ["  Acme Corp ", "Beta Ltd", "Beta Ltd", "  gamma co  ", "Delta Inc"],
        "Region": ["North", "North", "North", "North", "North"],
        "Item": ["Widget A", "Widget B", "Widget B", "Widget A", "Widget C"],
        "Quantity": [10, 5, 5, None, 3],
        "Unit_Price": [25.0, 40.0, 40.0, 25.0, 100.0],
        "Email": ["billing@acme.com", "ap@beta.com", "ap@beta.com", "info@gamma.com", "orders@delta.com"],
    })

    df_south = pd.DataFrame({
        "Order_ID": ["2001", "2002", "2003"],
        "Client": ["Acme Corp", "Epsilon LLC", "  zeta group "],
        "Region": ["South", "South", "South"],
        "Item": ["Widget C", "Widget A", "Widget B"],
        "Quantity": [2, 8, 4],
        "Unit_Price": [100.0, 25.0, 40.0],
        "Email": ["billing@acme.com", "finance@epsilon.com", "accounts@zeta.com"],
    })

    df_north.to_excel(file_a, index=False)
    df_south.to_excel(file_b, index=False)
    print("Created sample files in 'input_files/'.")


# ==============================================================================
# BLOCK 2: FILE MERGING
# What this does: Finds all .xlsx files in 'input_files/', reads each one,
# and stacks them together into a single combined DataFrame.
# ==============================================================================
def merge_excel_files(input_folder: Path) -> pd.DataFrame:
    excel_files = sorted(input_folder.glob("*.xlsx"))
    if not excel_files:
        raise FileNotFoundError(f"No .xlsx files found in {input_folder}")

    frames = []
    for file_path in excel_files:
        df = pd.read_excel(file_path)
        df["Source_File"] = file_path.name  # Track where each row came from
        frames.append(df)

    merged_df = pd.concat(frames, ignore_index=True)
    print(f"Merged {len(excel_files)} files ({len(merged_df)} total raw rows).")
    return merged_df


# ==============================================================================
# BLOCK 3: DATA CLEANING AND TOTAL CALCULATION
# What this does: Removes blank key rows and duplicates, trims extra spaces,
# standardizes text casing, fills missing quantities with 0, and calculates Total.
# ==============================================================================
def clean_and_enrich_data(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()

    # Drop rows missing Order_ID or Client
    cleaned = cleaned.dropna(subset=["Order_ID", "Client"])

    # Remove exact duplicate rows
    cleaned = cleaned.drop_duplicates()

    # Clean text columns (remove leading/trailing spaces and title-case names)
    for col in ["Order_ID", "Client", "Region", "Item"]:
        cleaned[col] = cleaned[col].astype(str).str.strip()
    cleaned["Client"] = cleaned["Client"].str.title()
    cleaned["Email"] = cleaned["Email"].astype(str).str.strip().str.lower()

    # Convert numbers safely and replace missing quantities with 0
    cleaned["Quantity"] = pd.to_numeric(cleaned["Quantity"], errors="coerce").fillna(0)
    cleaned["Unit_Price"] = pd.to_numeric(cleaned["Unit_Price"], errors="coerce").fillna(0.0)

    # Calculate line total
    cleaned["Total"] = cleaned["Quantity"] * cleaned["Unit_Price"]

    print(f"Cleaned data down to {len(cleaned)} valid rows.")
    return cleaned.reset_index(drop=True)


# ==============================================================================
# BLOCK 4: PIVOT TABLE CREATION
# What this does: Summarizes total sales by Client and Item using a pivot
# table, including row/column totals (margins).
# ==============================================================================
def create_sales_pivot(cleaned_df: pd.DataFrame) -> pd.DataFrame:
    pivot = pd.pivot_table(
        cleaned_df,
        values="Total",
        index="Client",
        columns="Item",
        aggfunc="sum",
        fill_value=0,
        margins=True,
        margins_name="Grand Total",
    )
    print("Created pivot table summary by Client and Item.")
    return pivot


# ==============================================================================
# BLOCK 5: EXCEL FORMATTING AND REPORT GENERATION
# What this does: Writes the cleaned data and pivot table into one formatted
# Excel workbook with styled headers, borders, currency format, and auto-width.
# ==============================================================================
def style_worksheet(ws, currency_cols=None):
    currency_cols = set(currency_cols or [])

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)
    thin_side = Side(border_style="thin", color="D9D9D9")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # Style header row (row 1)
    for col_idx in range(1, ws.max_column + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = cell_border

    # Style data rows and format currency
    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, ws.max_column + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = cell_border
            if col_idx in currency_cols and isinstance(cell.value, (int, float)):
                cell.number_format = "$#,##0.00"

    # Auto-adjust column widths with padding
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            len(str(ws.cell(row=r, column=col_idx).value or ""))
            for r in range(1, ws.max_row + 1)
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)


def generate_report(cleaned_df: pd.DataFrame, pivot_df: pd.DataFrame, output_path: Path):
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        cleaned_df.to_excel(writer, sheet_name="Cleaned_Data", index=False)
        pivot_df.to_excel(writer, sheet_name="Sales_Pivot")

    wb = load_workbook(output_path)

    # Format Cleaned_Data sheet (Unit_Price is col 6, Total is col 9)
    style_worksheet(wb["Cleaned_Data"], currency_cols={6, 9})

    # Format Sales_Pivot sheet (all numeric item/total columns from col 2 onward)
    pivot_ws = wb["Sales_Pivot"]
    pivot_currency_cols = set(range(2, pivot_ws.max_column + 1))
    style_worksheet(pivot_ws, currency_cols=pivot_currency_cols)

    wb.save(output_path)
    print(f"Saved formatted report to '{output_path}'.")


# ==============================================================================
# BLOCK 6: FILE SPLITTING
# What this does: Splits the cleaned dataset into separate Excel files—one
# file per Region (e.g., split_North.xlsx, split_South.xlsx).
# ==============================================================================
def split_by_region(cleaned_df: pd.DataFrame, output_folder: Path):
    split_folder = output_folder / "split_by_region"
    split_folder.mkdir(exist_ok=True)

    for region_name, group_df in cleaned_df.groupby("Region"):
        safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in region_name)
        file_path = split_folder / f"report_{safe_name}.xlsx"
        group_df.to_excel(file_path, index=False)
        print(f"Exported split file: '{file_path.name}' ({len(group_df)} rows).")


# ==============================================================================
# BLOCK 7: AUTOMATED INVOICING
# What this does: Groups orders by Client and creates a clean invoice Excel
# file for each client with itemized lines, subtotal, tax, and grand total.
# ==============================================================================
def generate_invoices(cleaned_df: pd.DataFrame, output_folder: Path, tax_rate: float = 0.10):
    invoices_folder = output_folder / "invoices"
    invoices_folder.mkdir(exist_ok=True)

    bold_font = Font(bold=True, size=11)
    title_font = Font(bold=True, size=16, color="1F4E78")

    for client_name, client_df in cleaned_df.groupby("Client"):
        safe_client = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in client_name)
        invoice_path = invoices_folder / f"invoice_{safe_client}.xlsx"

        # Aggregate duplicate items on the same client invoice
        lines = (
            client_df.groupby(["Order_ID", "Item", "Unit_Price"], as_index=False)
            .agg(Quantity=("Quantity", "sum"), Line_Total=("Total", "sum"))
        )

        subtotal = float(lines["Line_Total"].sum())
        tax_amount = round(subtotal * tax_rate, 2)
        grand_total = round(subtotal + tax_amount, 2)
        client_email = client_df["Email"].iloc[0]

        with pd.ExcelWriter(invoice_path, engine="openpyxl") as writer:
            lines.to_excel(writer, sheet_name="Invoice", startrow=6, index=False)

        wb = load_workbook(invoice_path)
        ws = wb["Invoice"]

        # Invoice header block
        ws["A1"] = "INVOICE"
        ws["A1"].font = title_font
        ws["A2"] = f"Bill To: {client_name}"
        ws["A3"] = f"Email: {client_email}"
        ws["A4"] = f"Tax Rate: {tax_rate * 100:.0f}%"

        # Totals block below the table
        summary_start_row = 8 + len(lines) + 1
        summary_rows = [
            ("Subtotal", subtotal),
            ("Tax", tax_amount),
            ("Grand Total", grand_total),
        ]

        for offset, (label, amount) in enumerate(summary_rows):
            r = summary_start_row + offset
            ws.cell(row=r, column=4, value=label).font = bold_font
            amt_cell = ws.cell(row=r, column=5, value=amount)
            amt_cell.font = bold_font
            amt_cell.number_format = "$#,##0.00"

        # Format currency columns in line items
        for r in range(8, 8 + len(lines)):
            ws.cell(row=r, column=3).number_format = "$#,##0.00"  # Unit_Price
            ws.cell(row=r, column=5).number_format = "$#,##0.00"  # Line_Total

        # Adjust column widths
        for col_idx in range(1, 6):
            col_letter = get_column_letter(col_idx)
            ws.column_dimensions[col_letter].width = 18

        wb.save(invoice_path)
        print(f"Generated invoice for '{client_name}' -> '{invoice_path.name}'.")


# ==============================================================================
# BLOCK 8: MAIN WORKFLOW RUNNER
# What this does: Runs all steps in order when you execute the script.
# ==============================================================================
def main():
    create_sample_data()

    raw_df = merge_excel_files(INPUT_DIR)
    cleaned_df = clean_and_enrich_data(raw_df)
    pivot_df = create_sales_pivot(cleaned_df)

    generate_report(cleaned_df, pivot_df, OUTPUT_DIR / "master_sales_report.xlsx")
    split_by_region(cleaned_df, OUTPUT_DIR)
    generate_invoices(cleaned_df, OUTPUT_DIR, tax_rate=0.10)

    print("\nAll Excel automation tasks completed successfully!")


if __name__ == "__main__":
    main()
