import streamlit as st
import pdfplumber
import pandas as pd
from typing import List, Dict, Any
from parser import AISParser
import io

def main():

    if 'final_df' not in st.session_state:
        st.session_state.final_df = None

    st.title('🍲 Tax data from Pdf extractor')
    st.subheader('...')

    if st.button("Reset"):
        st.session_state.final_df = None
        st.rerun()

    ais_file = st.file_uploader("Upload AIS tax file", type=["pdf"], accept_multiple_files=False)
    start_process = st.button("Start Extraction")

    # Show stuff to the screen if there's a prompt
    try:
        if ais_file and start_process:
            with st.spinner("Processing file..."):
                parser = AISParser(ais_file)
                parser.extract_and_preprocess()
                st.session_state.final_df = parser.parse()
        
        if st.session_state.final_df is not None and not st.session_state.final_df.empty:
            
            with st.expander("📊 View Extracted Tax Data Table", expanded=True):
                st.dataframe(
                    st.session_state.final_df, 
                    use_container_width=True
                    )
            
            st.download_button(
                label="**Download as CSV**",
                data=st.session_state.final_df.to_csv().encode("utf-8"),
                file_name=ais_file.name[:-4]+'.csv',
                mime='text/csv',
                icon=":material/download:",
            )

    except Exception as error:
        st.write("Some error while parsing", SystemExit(error))
    
    st.write("Made with ❤️ by Amogh Mahadev kokari ©️ 2026 _||_ [linkedin](https://www.linkedin.com/in/amoghkokari/) _||_ [Portfolio](https://amoghkokari.github.io/portfolio.pdf) _||_ [Github](https://github.com/amoghkokari)")        

if __name__ == "__main__":
    main()