from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List, Optional
from tools.Zapier_MCP import GmailTool
from tools.ComfyUI import ComfyUITool
import os
import glob
from dotenv import load_dotenv

load_dotenv()
@CrewBase
class Gmail():
    """Gmail crew"""
    
    agents_config = 'config/agents.yaml'
    tasks_config = 'config/tasks.yaml'

    model = os.getenv('MODEL')
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    COMFYUI_URL = os.getenv('COMFYUI_URL', 'http://127.0.0.1:8188')  # Default local ComfyUI URL
    TEST_IMAGE_URL = os.getenv('TEST_IMAGE_URL', '')  # Image URL from environment
    COMFYUI_OUTPUT_DIR = r"C:\Users\bizzz\OneDrive\Pictures\Automate_img"

    def __init__(self):
        # Find the latest image in the ComfyUI output directory at initialization time
        self.latest_image_path = self._find_latest_image()
        print(f"Initial latest image path: {self.latest_image_path}")
    
    def _find_latest_image(self) -> str:
        """Find the latest image in the ComfyUI output directory."""
        if not os.path.exists(self.COMFYUI_OUTPUT_DIR):
            print(f"ComfyUI output directory does not exist: {self.COMFYUI_OUTPUT_DIR}")
            return ""
            
        # First look for ComfyUI_ prefixed files
        comfyui_files = glob.glob(os.path.join(self.COMFYUI_OUTPUT_DIR, "ComfyUI_*.png"))
        if comfyui_files:
            latest_image = max(comfyui_files, key=os.path.getmtime)
            print(f"Found latest ComfyUI image: {latest_image}")
            return latest_image
            
        # If no ComfyUI_ files, look for any PNG
        image_files = glob.glob(os.path.join(self.COMFYUI_OUTPUT_DIR, "*.png"))
        if image_files:
            latest_image = max(image_files, key=os.path.getmtime)
            print(f"Found latest PNG image: {latest_image}")
            return latest_image
            
        print("No images found in ComfyUI output directory")
        return ""

    @agent
    def researcher(self) -> Agent:
        return Agent(
            config=self.agents_config['researcher'], # type: ignore[index]
            verbose=True
        )

    @agent
    def message_agent(self) -> Agent:
        """Create a message agent that converts research summaries into engaging Gmail messages"""
        return Agent(
            config=self.agents_config['message_agent'], # type: ignore[index]
            verbose=True
        )
    
    @agent
    def image_prompt_agent(self) -> Agent:
        """Create an image prompt agent that generates descriptive image prompts from research summaries"""
        return Agent(
            config=self.agents_config['image_prompt_agent'], # type: ignore[index]
            verbose=True
        )
    
    @agent
    def image_generation_agent(self) -> Agent:
        """Create an image generation agent that generates images using ComfyUI"""
        comfyui_tool = ComfyUITool(comfyui_url=self.COMFYUI_URL)
        
        return Agent(
            config=self.agents_config['image_generation_agent'], # type: ignore[index]
            verbose=True,
            tools=[comfyui_tool],
            context={
                "comfyui_output_dir": self.COMFYUI_OUTPUT_DIR
            }
        )
    
    @agent
    def gmail_message_agent(self) -> Agent:
        gmail_tool = GmailTool()
        
        return Agent(
            config=self.agents_config['gmail_message_agent'], # type: ignore[index]
            verbose=True,
            tools=[gmail_tool],
            context={
                "comfyui_output_dir": self.COMFYUI_OUTPUT_DIR,
                "receiver_email": "{receiver_email}",  # This will be replaced with the actual value
                "image_url": self.TEST_IMAGE_URL,  # Add the image URL to the context
                "latest_image_path": self.latest_image_path  # Add the latest image path found at init
            }
        )
    
    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_task'], # type: ignore[index]
        )
    
    @task
    def message_task(self) -> Task:
        return Task(
            config=self.tasks_config['message_task'], # type: ignore[index]
        )
    
    @task
    def image_prompt_task(self) -> Task:
        return Task(
            config=self.tasks_config['image_prompt_task'], # type: ignore[index]
        )
    
    @task
    def image_generation_task(self) -> Task:
        return Task(
            config=self.tasks_config['image_generation_task'], # type: ignore[index]
        )
    
    @task
    def gmail_message_task(self) -> Task:
        # Find the latest image again right before this task runs
        # This ensures we have the most recent image after ComfyUI generation
        latest_image = self._find_latest_image()
        print(f"Latest image for Gmail task: {latest_image}")
        
        # Pass the information as task description context instead
        task_config = self.tasks_config['gmail_message_task'].copy() # type: ignore[index]
        if "description" in task_config:
            task_config["description"] = task_config["description"].replace(
                "{latest_comfyui_image}", latest_image if latest_image else "Not found"
            )
        
        return Task(
            config=task_config
        )

    @crew
    def crew(self) -> Crew:
        """Creates the Gmail crew"""
        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
        )
