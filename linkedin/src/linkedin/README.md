# LinkedIn Poster

This tool allows you to generate images using ComfyUI and post them to LinkedIn with captions.

## Features

- Generate images from text prompts using ComfyUI
- Use existing input images for image generation (img2img capabilities)
- Save generated images to a configurable directory
- Post content to LinkedIn with generated images
- Support for the crew-based workflow with multiple agents

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Create a `.env` file with the following variables:
   ```
   MODEL=your-model
   GEMINI_API_KEY=your-gemini-api-key
   COMFYUI_URL=http://127.0.0.1:8188
   ```

3. Make sure ComfyUI is running and configured properly
   - Install ComfyUI: https://github.com/comfyanonymous/ComfyUI
   - Download the required models for image generation

4. Configure Zapier MCP for LinkedIn:
   - Set up a Zapier account with Multi-Chain Protocol (MCP) support
   - Create a LinkedIn connection in Zapier
   - The `server_url` in `tools/Zapier_MCP.py` should be updated with your own Zapier MCP URL

## Usage

### Using the CrewAI Workflow

The CrewAI workflow uses multiple agents to:

1. Research a topic
2. Create a caption
3. Generate an image prompt
4. Generate an image and post to LinkedIn

Run the workflow:

```
python main.py --topic "coffee"
```

### Testing Image Generation and LinkedIn Posting

For quick testing of image generation and LinkedIn posting:

```
python test_image_posting.py --input-image /path/to/image.jpg --prompt "Your image prompt" --caption "Your LinkedIn caption"
```

Options:
- `--input-image`: Path to an input image (optional)
- `--prompt`: Image generation prompt (default: coffee scene)
- `--output-dir`: Directory to save generated images (default: D:\Crewai\generated_images)
- `--caption`: LinkedIn post caption

## Image Path Handling

The system is configured to:
- Save input images to `D:\Crewai\generated_images` by default
- Generate output images to the same directory
- Reference images from this location when posting to LinkedIn

You can customize this path in the tools as needed:
- `ComfyUITool` accepts an `output_path` parameter
- `output_path` parameter should be a valid directory where images will be saved

## Troubleshooting

- If you encounter issues with ComfyUI connection, make sure ComfyUI is running and the URL is correct in your `.env` file.
- LinkedIn posting issues may be related to your Zapier MCP configuration or LinkedIn permissions.
- Image errors may occur if paths don't exist or if there are permission issues.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 