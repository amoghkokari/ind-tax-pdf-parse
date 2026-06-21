import pdfplumber
import pandas as pd
from typing import List, Dict, Any
import io

class AISParser:
    """Parser for Annual Information Statement (AIS) PDFs with strict column matching."""
    
    def __init__(self, pdf_file):
        self.pdf_file = pdf_file
        self.all_tables = []
        
        # Define strict schemas provided by user
        self.DATA_COLUMNS = ['SR. NO.', 'QUARTER', 'DATE OF PAYMENT/CREDIT', 'AMOUNT PAID/CREDITED', 'TDS DEDUCTED', 'TDS DEPOSITED', 'STATUS']
        self.META_COLUMNS = ['SR. NO.', 'INFORMATION CODE', 'INFORMATION DESCRIPTION', 'INFORMATION SOURCE', 'COUNT', 'AMOUNT']
        
        # Type 1 sparse variations found in AIS PDFs
        self.META_TYPE1 = ['SR. NO.', 'INFORMATION CODE', None, 'INFORMATION DESCRIPTION', None, 'INFORMATION SOURCE', None, None, 'COUNT', 'AMOUNT', None]
        self.DATA_TYPE1 = ['SR. NO.', 'QUARTER', 'DATE OF PAYMENT/CREDIT', None, 'AMOUNT PAID/CREDITED', None, 'TDS DEDUCTED', 'TDS DEPOSITED', None, None, 'STATUS']

    def extract_and_preprocess(self):
        """Extracts tables and merges fragmented metadata/data blocks."""
        raw_tables = []
        with pdfplumber.open(self.pdf_file) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                if tables: raw_tables.extend(tables)
        
        processed = []
        buffer = None
        for table in raw_tables:
            if not table or not table[0]: continue
            
            # Rule: If we have metadata in buffer, only merge if the next table is the specific DATA header
            if buffer and table[0] == self.DATA_COLUMNS:
                buffer.extend(table)
                processed.append(buffer)
                buffer = None
            # Rule: Identify potential metadata blocks that are split from their data
            elif len(table) < 3 and table[0] == self.META_COLUMNS:
                buffer = table.copy()
            else:
                processed.append(table)
        self.all_tables = processed

    def parse(self) -> pd.DataFrame:
        dct_ais = {k: [] for k in ['IS SR. NO', 'SR. NO.', 'QUARTER', 'DATE OF PAYMENT/CREDIT', 'AMOUNT PAID/CREDITED', 'TDS DEDUCTED', 'TDS DEPOSITED', 'STATUS', 'INFORMATION CODE', 'INFORMATION DESCRIPTION', 'INFORMATION SOURCE', 'COUNT', 'AMOUNT']}
        
        meta = {'sr_no': None, 'ic': None, 'id': None, 'isc': None, 'count': 0, 'amt': None}
        tkount = 0

        for table in self.all_tables:
            if len(table) < 2: continue

            # 1. Check for combined Metadata + Data (Type 1 Sparse)
            if len(table) > 2 and table[0] == self.META_TYPE1 and table[2] == self.DATA_TYPE1:
                try:
                    sr_val = table[1][0]
                    meta.update({'sr_no': int(sr_val) if sr_val is not None else None, 'ic': table[1][1], 'id': table[1][3], 'isc': table[1][5], 'count': int(table[1][8]) if table[1][8] is not None else 0, 'amt': table[1][9]})
                except (ValueError, TypeError):
                    pass
                tkount = meta['count']
                self._append_rows(dct_ais, table[3:], meta, tkount, is_type_1=True)
                tkount -= (len(table) - 3)

            # 2. Check for combined Metadata + Data (Type 2 Standard)
            elif len(table) > 2 and table[0] == self.META_COLUMNS and table[2] == self.DATA_COLUMNS:
                try:
                    sr_val = table[1][0]
                    meta.update({'sr_no': int(sr_val) if sr_val is not None else None, 'ic': table[1][1], 'id': table[1][2], 'isc': table[1][3], 'count': int(table[1][4]) if table[1][4] is not None else 0, 'amt': table[1][5]})
                except (ValueError, TypeError):
                    pass
                tkount = meta['count']
                self._append_rows(dct_ais, table[3:], meta, tkount, is_type_1=False)
                tkount -= (len(table) - 3)

            # 3. Check for Continuation Tables (Strictly matching Data Columns)
            elif tkount > 0 and table[0] == self.DATA_COLUMNS:
                self._append_rows(dct_ais, table[1:], meta, tkount, is_type_1=False)
                tkount -= (len(table) - 1)

        return pd.DataFrame(dct_ais)

    def _append_rows(self, dct, rows, meta, limit, is_type_1):
        for row in rows:
            if limit <= 0: break
            # Final strict check: Row must have expected column count to be valid data
            expected_len = 11 if is_type_1 else 7
            if len(row) < expected_len: continue
            
            for k, v in zip(['IS SR. NO', 'INFORMATION CODE', 'INFORMATION DESCRIPTION', 'INFORMATION SOURCE', 'COUNT', 'AMOUNT'], 
                            [meta['sr_no'], meta['ic'], meta['id'], meta['isc'], meta['count'], meta['amt']]):
                dct[k].append(v)
            
            dct['SR. NO.'].append(row[0])
            dct['QUARTER'].append(row[1])
            dct['DATE OF PAYMENT/CREDIT'].append(row[2])
            dct['AMOUNT PAID/CREDITED'].append(row[4] if is_type_1 else row[3])
            dct['TDS DEDUCTED'].append(row[6] if is_type_1 else row[4])
            dct['TDS DEPOSITED'].append(row[7] if is_type_1 else row[5])
            dct['STATUS'].append(row[10] if is_type_1 else row[6])
            limit -= 1
