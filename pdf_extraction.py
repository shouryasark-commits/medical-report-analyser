# Import the pdfplumber library to handle PDF layouts and tables
import pdfplumber

def extract_report_text(pdf_path):
    # Initialize an empty string to store the combined text from all pages
    full_text = ""

    # Open the PDF file using the provided file path
    # pdf is a pdf object of the actual blood report in pdf format
    with pdfplumber.open(pdf_path) as pdf:
        # Loop through every page in the document
        for i, page in enumerate(pdf.pages):
            # pdf.pages is a list of PDF pages = [PDF page object-1, PDF pge object-2, ....]
            # pdf object is a list of Page objects

            # Extract raw text from the current page
            page_content = page.extract_text()
            # Each Page object has the method .extract_text(), to pull out the text content from that page.

            # Check if text was successfully found on the page to prevent crashing 
            # when trying to read from a blank page

            if page_content:
                # Append the page content to our main string, adding a newline for spacing
                full_text += page_content + "\n"
                # full_text = "text content of page 1"
                            #"text content of page 2"
                            # text content of page 3"

            # return pdf.pages just returns the objects, not their contents.
            # You need to loop through and call .extract_text() to actually retrieve the text.

    # Return the single, long string variable containing everything from the report
    # i.e. content of all the pages of the blood report
    return full_text




