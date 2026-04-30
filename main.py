import sys
from analyzer import analyze_earnings_call, format_report, load_transcript, save_results

# Sample transcript for testing
SAMPLE_TRANSCRIPT = """
Good morning, and thank you for joining our Q3 2024 earnings call.
I'm pleased to report that revenue grew 18% year over year to 2.4 billion dollars,
exceeding our guidance of 15% growth. Our cloud segment was the standout performer,
growing 34% and now representing 40% of total revenue.

However, we did face headwinds in our hardware division, where supply chain
disruptions impacted margins by approximately 200 basis points. We expect these
challenges to persist through Q1 2025.

Looking ahead, we are raising our full year guidance to 22% revenue growth,
driven by strong enterprise demand and our new AI product line launching in December.
We remain cautious about macroeconomic conditions but confident in our execution.

Operating margins improved to 24%, up from 21% last year, reflecting our
ongoing cost discipline initiatives. We repurchased 500 million dollars in shares
this quarter and announced a new 2 billion dollar buyback program.
"""


def main():

    # Check if user passed a transcript file as argument
    # Usage: python main.py transcript.txt
    # If no file given, use the sample transcript
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
        print(f"Loading transcript from file: {filepath}")
        transcript = load_transcript(filepath)
    else:
        print("No file provided. Using sample transcript.")
        print("Tip: Run 'python main.py your_transcript.txt' to analyse your own file.\n")
        transcript = SAMPLE_TRANSCRIPT

    print("Analysing earnings call transcript...")
    print("Please wait...\n")

    try:
        analysis = analyze_earnings_call(transcript)
    except ValueError as e:
        print(f"Error: {e}")
        return
    except Exception as e:
        print(f"Unexpected error: {e}")
        return

    # Print the formatted report
    report = format_report(analysis)
    print(report)

    # Save raw JSON output
    save_results(analysis, "analysis_output.json")
    print("Raw JSON saved to analysis_output.json")


if __name__ == "__main__":
    main()