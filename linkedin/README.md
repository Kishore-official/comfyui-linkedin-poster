# LinkedIn Content Generator

This project uses CrewAI to generate and publish LinkedIn content based on a specific topic. It employs a multi-agent system to research, create captions, generate image prompts, and publish content to LinkedIn automatically.

## Features

- Research Agent: Researches and summarizes information about a given topic
- Caption Agent: Creates engaging LinkedIn captions from research summaries
- Image Prompt Agent: Generates descriptive prompts for AI image generation
- Publishing Agent: Posts the caption with a generated image to LinkedIn
- ComfyUI Integration: Generates images based on the image prompts

## Prerequisites

- Python 3.8+
- ComfyUI running locally or accessible via URL
- Zapier MCP integration for LinkedIn posting

## Setup

1. Clone the repository
2. Install required packages:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file with the following variables:
   ```
   MODEL=gpt-4-turbo # or your preferred model
   COMFYUI_URL=http://127.0.0.1:8188 # your ComfyUI server URL
   ```

## Usage

Run the script with a topic and optional date:

```bash
python src/linkedin/main.py --topic "Your topic" --date "DD/MM/YYYY"
```

Arguments:
- `--topic`: The topic to research and create content about (default: "AI technology trends")
- `--date`: Date in DD/MM/YYYY format (default: current date)

## Process Flow

1. The Research Agent researches the provided topic and creates a summary
2. The Caption Agent converts the summary into an engaging LinkedIn caption
3. The Image Prompt Agent creates a descriptive image prompt based on the research
4. The Publishing Agent:
   - Generates an image using ComfyUI
   - Posts the caption and image to LinkedIn

## Customization

- Modify the agent configurations in `src/linkedin/config/agents.yaml`
- Update the task configurations in `src/linkedin/config/tasks.yaml`
- Adjust the ComfyUI workflow in `src/linkedin/tools/ComfyUI.py`

## Notes

- Ensure ComfyUI is properly set up with the required models
- Check that your Zapier MCP integration is correctly configured for LinkedIn access
