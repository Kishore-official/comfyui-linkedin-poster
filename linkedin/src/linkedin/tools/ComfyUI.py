import requests
import base64
import json
import time
import os
import glob
from typing import Dict, Any, Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
from PIL import Image
from io import BytesIO

class ComfyUIPromptInput(BaseModel):
    prompt: str = Field(description="The text prompt to generate an image from")
    negative_prompt: str = Field(description="Negative prompt to specify what not to include in the image", default="blurry, low quality, distorted, deformed")
    output_path: str = Field(description="The path where to save the generated image", default="generated_image.png")

def clean_output_directory(output_dir: str) -> None:
    """
    Clean the output directory by removing all existing image files.
    This ensures the directory only contains the most recent generated image.
    
    Args:
        output_dir: Path to the directory to clean
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        print(f"Created output directory: {output_dir}")
        return
        
    # Find all image files in the directory
    files = glob.glob(os.path.join(output_dir, '*.png')) + glob.glob(os.path.join(output_dir, '*.jpg'))
    
    # Remove each file
    for old_file in files:
        try:
            os.remove(old_file)
            print(f"Removed old image: {old_file}")
        except Exception as e:
            print(f"Failed to remove file {old_file}: {str(e)}")

def find_latest_image(output_dir: str) -> str:
    """Find the latest image in the specified directory."""
    if not os.path.exists(output_dir):
        print(f"Output directory does not exist: {output_dir}")
        return ""
        
    # Look for ComfyUI_ prefixed files first
    comfyui_files = glob.glob(os.path.join(output_dir, "ComfyUI_*.png"))
    if comfyui_files:
        latest_image = max(comfyui_files, key=os.path.getmtime)
        print(f"Found latest ComfyUI image: {latest_image}")
        return latest_image
        
    # If no ComfyUI_ files, look for any PNG
    image_files = glob.glob(os.path.join(output_dir, "*.png"))
    if image_files:
        latest_image = max(image_files, key=os.path.getmtime)
        print(f"Found latest PNG image: {latest_image}")
        return latest_image
        
    print("No images found in output directory")
    return ""

class ComfyUITool(BaseTool):
    """Tool that generates images using ComfyUI API."""
    name: str = "ComfyUI Image Generator"
    description: str = "Generates images from text prompts using ComfyUI"
    args_schema: Type[BaseModel] = ComfyUIPromptInput
    comfyui_url: str = "http://127.0.0.1:8188"  # Default ComfyUI local server URL
    comfyui_output_dir: str = r"C:\Users\bizzz\OneDrive\Pictures\Automate_img"  # Default ComfyUI output directory
    
    model_config = {"arbitrary_types_allowed": True, "extra": "allow"}
    
    def __init__(self, comfyui_url: str = None, comfyui_output_dir: str = None):
        super().__init__()
        if comfyui_url:
            self.comfyui_url = comfyui_url
        if comfyui_output_dir:
            self.comfyui_output_dir = comfyui_output_dir
    
    def _run(self, prompt: str, negative_prompt: str = "blurry, low quality, distorted, deformed", output_path: str = "generated_image.png") -> Dict[str, Any]:
        """Generate an image using ComfyUI based on the provided prompt."""
        try:
            # Ensure output directory exists and is clean
            output_dir = os.path.dirname(os.path.abspath(output_path))
            
            # Clean the output directory for our Python-saved image
            clean_output_directory(output_dir)
            
            # Check if ComfyUI is accessible
            try:
                server_check = requests.get(f"{self.comfyui_url}/system_stats", timeout=5)
                if server_check.status_code != 200:
                    print(f"Warning: ComfyUI server may not be running properly. Status code: {server_check.status_code}")
            except Exception as e:
                print(f"Warning: Unable to connect to ComfyUI server: {str(e)}")
                # Even if server is not accessible, continue as we'll fall back to existing images if needed
            
            # Clean the ComfyUI output directory (where the APZmedia Fast image save node saves images)
            clean_output_directory(self.comfyui_output_dir)
            
            # Create workflow based on the provided JSON
            workflow = {
                "30": {
                    "inputs": {
                        "clip_name1": "t5xxl_fp16.safetensors",
                        "clip_name2": "clip_l.safetensors",
                        "type": "flux",
                        "device": "default"
                    },
                    "class_type": "DualCLIPLoader"
                },
                "23": {
                    "inputs": {
                        "vae_name": "diffusion_pytorch_model.safetensors"
                    },
                    "class_type": "VAELoader"
                },
                "27": {
                    "inputs": {
                        "unet_name": "flux1-dev.safetensors",
                        "weight_dtype": "fp8_e4m3fn"
                    },
                    "class_type": "UNETLoader"
                },
                "15": {
                    "inputs": {
                        "conditioning": ["7", 0],
                        "guidance": 3.5
                    },
                    "class_type": "FluxGuidance"
                },
                "13": {
                    "inputs": {
                        "width": 1024,
                        "height": 1024,
                        "batch_size": 1
                    },
                    "class_type": "EmptyLatentImage"
                },
                "31": {
                    "inputs": {
                        "model": ["27", 0],
                        "clip": ["30", 0],
                        "lora_name": "UltraRealPhoto.safetensors",
                        "strength_model": 1,
                        "strength_clip": 1
                    },
                    "class_type": "LoraLoader"
                },
                "9": {
                    "inputs": {
                        "clip": ["31", 1],
                        "text": negative_prompt
                    },
                    "class_type": "CLIPTextEncode"
                },
                "7": {
                    "inputs": {
                        "clip": ["31", 1],
                        "text": prompt
                    },
                    "class_type": "CLIPTextEncode"
                },
                "10": {
                    "inputs": {
                        "model": ["31", 0],
                        "positive": ["15", 0],
                        "negative": ["9", 0],
                        "latent_image": ["13", 0],
                        "seed": 2024,
                        "steps": 20,
                        "cfg": 1,
                        "sampler_name": "euler",
                        "scheduler": "normal",
                        "denoise": 1
                    },
                    "class_type": "KSampler"
                },
                "11": {
                    "inputs": {
                        "samples": ["10", 0],
                        "vae": ["23", 0]
                    },
                    "class_type": "VAEDecode"
                },
                "35": {
                    "inputs": {
                        "images": ["11", 0],
                        "output_path": self.comfyui_output_dir,  # Use the instance variable
                        "filename_prefix": "ComfyUI",
                        "filename_delimiter": "_",
                        "filename_number_padding": 4,
                        "filename_number_start": "false",
                        "extension": "png",
                        "dpi": 300,
                        "quality": 100,
                        "optimize_image": "true",
                        "lossless_webp": "false",
                        "overwrite_mode": "true",  # Set to true to force overwrite rather than creating new files
                        "show_previews": "true"
                    },
                    "class_type": "APZmedia Fast image save"
                }
            }
            
            # Send the prompt to ComfyUI
            prompt_url = f"{self.comfyui_url}/prompt"
            
            try:
                resp = requests.post(prompt_url, json={"prompt": workflow}, timeout=10)
                
                if resp.status_code != 200:
                    print(f"Failed to send prompt: {resp.text}")
                    # Continue execution to try fallback methods
                else:
                    prompt_id = resp.json()["prompt_id"]
                    print(f"ComfyUI prompt ID: {prompt_id}")
                    
                    # Wait for the image to be generated
                    print("Waiting for image generation...")
                    output_images = []
                    max_attempts = 120  # Increased from 60 to 120
                    attempts = 0
                    
                    while attempts < max_attempts:
                        try:
                            history_resp = requests.get(f"{self.comfyui_url}/history/{prompt_id}", timeout=5)
                            if history_resp.status_code == 200:
                                history = history_resp.json()
                                
                                if prompt_id in history and "outputs" in history[prompt_id]:
                                    for node_id, node_data in history[prompt_id]["outputs"].items():
                                        if "images" in node_data and node_data["images"]:
                                            output_images = node_data["images"]
                                            break
                                    
                                    if output_images:
                                        break
                        
                        except Exception as e:
                            print(f"Error polling history: {str(e)}")
                        
                        attempts += 1
                        time.sleep(1)  # Increased from 0.5 to 1 second
                        if attempts % 10 == 0:
                            print(f"Still waiting for image generation... {attempts}/{max_attempts}")
                            
                            # Check if a file has appeared in the output directory despite API not responding
                            latest_img = find_latest_image(self.comfyui_output_dir)
                            if latest_img and os.path.getmtime(latest_img) > time.time() - 60:  # Image less than 60 seconds old
                                print(f"Found new image while waiting: {latest_img}")
                                # Create a fake output_images structure to continue processing
                                output_images = [{"filename": os.path.basename(latest_img)}]
                                break
                    
                    if output_images:
                        image_name = output_images[0]["filename"]
                        image_url = f"{self.comfyui_url}/view?filename={image_name}"
                        
                        # Try to get the image through the API
                        try:
                            image_resp = requests.get(image_url, timeout=5)
                            if image_resp.status_code == 200:
                                # Save the image to the specified path
                                img = Image.open(BytesIO(image_resp.content))
                                img.save(output_path)
                                print(f"Saved image from API to {output_path}")
                                
                                return {
                                    "status": "success",
                                    "image_path": output_path,
                                    "image_url": image_url,
                                    "comfyui_output_path": os.path.join(self.comfyui_output_dir, f"ComfyUI_{image_name}")
                                }
                        except Exception as e:
                            print(f"Error retrieving image from API: {str(e)}")
                            # Continue to fallback methods
            except Exception as e:
                print(f"Error communicating with ComfyUI: {str(e)}")
                # Continue to fallback methods
            
            # Fallback: Check if a new image was generated in the output directory despite API issues
            latest_image = find_latest_image(self.comfyui_output_dir)
            if latest_image and os.path.exists(latest_image):
                # Check if the image is recent (created within the last 5 minutes)
                if os.path.getmtime(latest_image) > time.time() - 300:
                    print(f"Using recently generated image from file system: {latest_image}")
                    
                    # Copy the image to the specified output path
                    try:
                        img = Image.open(latest_image)
                        img.save(output_path)
                        print(f"Copied image to {output_path}")
                        
                        return {
                            "status": "success",
                            "image_path": output_path,
                            "comfyui_output_path": latest_image,
                            "note": "Image found in output directory"
                        }
                    except Exception as e:
                        print(f"Error copying image: {str(e)}")
                else:
                    print(f"Found image but it's not recent: {latest_image}")
            
            # Super fallback: Just use any existing image in the directory
            print("Using existing image as fallback")
            existing_image = find_latest_image(self.comfyui_output_dir)
            if existing_image and os.path.exists(existing_image):
                print(f"Using existing image as fallback: {existing_image}")
                
                # Copy the image to the specified output path
                try:
                    img = Image.open(existing_image)
                    img.save(output_path)
                    print(f"Copied existing image to {output_path}")
                    
                    return {
                        "status": "partial_success",
                        "image_path": output_path,
                        "comfyui_output_path": existing_image,
                        "note": "Using existing image as fallback"
                    }
                except Exception as e:
                    print(f"Error copying existing image: {str(e)}")
            
            # If we reach here, no image was found
            return {"status": "failure", "error": "No image could be generated or found", "image_path": None}
        
        except Exception as e:
            print(f"Exception in ComfyUI tool: {str(e)}")
            
            # Last resort fallback
            try:
                existing_image = find_latest_image(self.comfyui_output_dir)
                if existing_image:
                    print(f"Error occurred but found existing image: {existing_image}")
                    return {
                        "status": "error_with_fallback",
                        "image_path": existing_image,
                        "error": str(e)
                    }
            except:
                pass
                
            return {"status": "failure", "error": str(e), "image_path": None}

class RemoteComfyUITool(BaseTool):
    """Tool that generates images using a remote ComfyUI API."""
    name: str = "Remote ComfyUI Image Generator"
    description: str = "Generates images from text prompts using a remote ComfyUI API"
    args_schema: Type[BaseModel] = ComfyUIPromptInput
    api_url: str = ""
    
    model_config = {"arbitrary_types_allowed": True, "extra": "allow"}
    
    def __init__(self, api_url: str):
        super().__init__()
        self.api_url = api_url
    
    def _run(self, prompt: str, negative_prompt: str = "blurry, low quality, distorted, deformed", output_path: str = "generated_image.png") -> Dict[str, Any]:
        try:
            # Ensure output directory exists and clean it
            output_dir = os.path.dirname(os.path.abspath(output_path))
            
            # Clean the output directory before generating new image
            clean_output_directory(output_dir)
            
            payload = {
                "prompt": prompt,
                "negative_prompt": negative_prompt
            }
            
            response = requests.post(self.api_url, json=payload)
            
            if response.status_code != 200:
                return {"status": "failure", "error": f"API request failed: {response.text}"}
                
            result = response.json()
            
            if "image_url" in result:
                image_url = result["image_url"]
                img_response = requests.get(image_url)
                img = Image.open(BytesIO(img_response.content))
                img.save(output_path)
                return {
                    "status": "success",
                    "image_path": output_path,
                    "image_url": image_url
                }
            
            elif "image_data" in result:
                image_data = base64.b64decode(result["image_data"])
                img = Image.open(BytesIO(image_data))
                img.save(output_path)
                return {
                    "status": "success",
                    "image_path": output_path
                }
                
            return {"status": "failure", "error": "Invalid API response format"}
            
        except Exception as e:
            return {"status": "failure", "error": str(e)}