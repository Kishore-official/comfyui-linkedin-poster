#!/usr/bin/env python
import sys
import warnings
import datetime
import argparse
import traceback
import os

from crew import Gmail

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def format_date(date_str):
    """Format date string from DD/MM/YYYY to a more readable format."""
    try:
        date_obj = datetime.datetime.strptime(date_str, "%d/%m/%Y")
        return date_obj.strftime("%B %d, %Y")  # Format as "Month Day, Year"
    except ValueError:
        print(f"Error: Invalid date format. Please use DD/MM/YYYY format. Got: {date_str}")
        sys.exit(1)


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Gmail content generation and emailing.")
    parser.add_argument("--topic", type=str, default="technology trends", 
                        help="Topic to research and create content about")
    parser.add_argument("--date", type=str, default=datetime.datetime.now().strftime("%d/%m/%Y"),
                        help="Date in DD/MM/YYYY format to use in content")
    parser.add_argument("--receiver_email", type=str, default=None,
                        help="Email address of the recipient")
    
    return parser.parse_args()


def run():
    """
    Run the Gmail content generation and emailing crew.
    """
    try:
        args = parse_args()
        
        # Format the date for better readability
        formatted_date = format_date(args.date)
        
        # Check for receiver_email
        if args.receiver_email is None:
            print("Warning: No receiver email provided, using default test email")
            receiver_email = "kishore5nov2001@gmail.com"
        else:
            receiver_email = args.receiver_email
        
        # Use the command line arguments
        inputs = {
            'topic': "Lion",
            'date': formatted_date,
            'receiver_email': "kishore5nov2001@gmail.com"
        }
        
        print(f"Starting Gmail crew with inputs: {inputs}")
        
        # Ensure ComfyUI URL is set
        if 'COMFYUI_URL' not in os.environ:
            print("Warning: COMFYUI_URL environment variable not set. Using default http://127.0.0.1:8188")
            print("Tip: Make sure ComfyUI is running for image generation. If not, existing images will be used.")
        
        # Run the crew with sequential process
        Gmail().crew().kickoff(inputs=inputs)
        
        print("Crew execution completed successfully!")
        
    except Exception as e:
        print(f"Error during execution: {str(e)}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    run()


