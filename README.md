<div align="center">

# 🎨📧 ComfyUI Content + Image Emailer

### A 5-agent pipeline: research a topic, generate an AI image with ComfyUI, and email both via Zapier

[![CrewAI](https://img.shields.io/badge/CrewAI-Multi--Agent-FF5A1F?style=for-the-badge)](https://crewai.com/)
[![ComfyUI](https://img.shields.io/badge/ComfyUI-Image_Generation-6E56CF?style=for-the-badge)](https://github.com/comfyanonymous/ComfyUI)
[![Gemini](https://img.shields.io/badge/Gemini-LLM-8E75B2?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Zapier](https://img.shields.io/badge/Zapier-MCP_Gmail_Send-FF4A00?style=for-the-badge&logo=zapier&logoColor=white)](https://zapier.com/)
[![Cloudinary](https://img.shields.io/badge/Cloudinary-Image_Hosting-3448C5?style=for-the-badge&logo=cloudinary&logoColor=white)](https://cloudinary.com/)

[![Agents](https://img.shields.io/badge/Agents-5-blueviolet?style=flat-square)](#the-crew)

</div>

A [CrewAI](https://crewai.com) pipeline that researches a topic, turns the findings into both a friendly Gmail message and an AI-generated image (via a local **ComfyUI** server), then sends the email with the image attached using **Zapier MCP**.

## 🤖 The Crew

| Agent | Role |
|---|---|
| 🔍 **Researcher** | Gathers 10 key points on the given topic |
| ✉️ **Message Agent** | Converts the research into a concise, friendly Gmail message with subject line |
| 🎨 **Image Prompt Agent** | Distills the research into a focused, ComfyUI-ready image prompt (≤60 words) |
| 🖼️ **Image Generation Agent** | Calls a local ComfyUI server to generate the image, handles errors and simplification |
| 📧 **Gmail Message Agent** | Sends the final email + image attachment via Zapier MCP, with fallback image-lookup logic |

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Agent Framework | CrewAI |
| LLM | Gemini |
| Image Generation | ComfyUI (local server, via REST) |
| Image Hosting | Cloudinary |
| Email Delivery | Gmail via Zapier MCP |

## 🚀 Getting Started

```bash
pip install -r requirements.txt
cd linkedin
crewai install

# Add to .env: MODEL, GEMINI_API_KEY, CLOUDINARY_CLOUD_NAME,
# CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET

crewai run
```

Requires a running local ComfyUI server for image generation. Customize agents/tasks in `linkedin/src/linkedin/config/`.

## 📬 Contact

- **Email:** arunkishore757@gmail.com
- **GitHub:** [@Kishore-official](https://github.com/Kishore-official)
