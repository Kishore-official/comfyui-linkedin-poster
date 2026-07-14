import asyncio
import json
import os
import glob
import base64
import time
import mimetypes
from typing import Any, Dict, Optional, Type, List
from PIL import Image
import io
import logging

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport
from crewai.tools import BaseTool

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("GmailTool")

# Load .env values
load_dotenv()

class GmailInputSchema(BaseModel):
    to: str = Field(description="The email address of the receiver")
    subject: str = Field(description="The subject of the email")
    body: Optional[str] = Field(description="The plain text body of the email", default="")
    body_html: Optional[str] = Field(description="The HTML body of the email", default="")
    body_type: str = Field(description="The type of email body (text or html)", default="text")
    image_path: Optional[str] = Field(description="Path to image to attach to the email", default="")
    image_url: Optional[str] = Field(description="URL to image to attach to the email", default="")
    attachments: Optional[List[str]] = Field(description="List of file paths or URLs to attach", default=[])
    from_name: Optional[str] = Field(description="Name to display as sender", default="")
    add_signature_default: Optional[bool] = Field(description="Whether to add the default signature", default=True)
    label: Optional[str] = Field(description="Gmail label to apply to the email", default="")

class GmailTool(BaseTool):
    """Tool that sends an email using Gmail."""
    name: str = "Gmail Sender"
    description: str = "Sends emails using Gmail through Zapier's Multi-Chain Protocol"
    args_schema: Type[BaseModel] = GmailInputSchema
    
    # Define a model config that allows arbitrary attributes
    model_config = {"arbitrary_types_allowed": True, "extra": "allow"}
    
    def __init__(self):
        super().__init__()
        
    def _find_latest_image_in_automate_folder(self) -> str:
        """Find the most recent image in the Automate_img folder."""
        automate_folder = "C:\\Users\\bizzz\\OneDrive\\Pictures\\Automate_img"
        
        if not os.path.exists(automate_folder):
            logger.error(f"Automate_img folder does not exist: {automate_folder}")
            return ""
            
        # Look for any image files (png, jpg, jpeg)
        image_files = []
        for ext in ["*.png", "*.jpg", "*.jpeg"]:
            image_files.extend(glob.glob(os.path.join(automate_folder, ext)))
            
        if not image_files:
            logger.warning("No image files found in Automate_img folder")
            return ""
            
        # Sort by modification time and get the most recent
        latest_image = max(image_files, key=os.path.getmtime)
        
        # Get file details
        file_stat = os.stat(latest_image)
        file_size = file_stat.st_size / 1024  # size in KB
        modified_time = time.ctime(file_stat.st_mtime)
        
        logger.info(f"Found latest image: {latest_image}")
        logger.info(f"File info: {os.path.basename(latest_image)}, {file_size:.2f} KB, modified: {modified_time}")
        
        return latest_image
    
    def _validate_and_resize_image(self, image_path, max_size_kb=2000):
        """Validate the image and resize it if needed to ensure it can be attached."""
        try:
            # Check if file exists and is readable
            if not os.path.exists(image_path) or not os.access(image_path, os.R_OK):
                logger.error(f"Image file doesn't exist or isn't readable: {image_path}")
                return None
                
            # Check file size
            file_size_kb = os.path.getsize(image_path) / 1024
            logger.info(f"Image size: {file_size_kb:.2f} KB")
            
            # If file is already small enough, return the original path
            if file_size_kb <= max_size_kb:
                return image_path
                
            # Resize the image if it's too large
            logger.info(f"Image is too large ({file_size_kb:.2f} KB), resizing to under {max_size_kb} KB")
            
            # Create a temporary filename for the resized image
            filename, ext = os.path.splitext(image_path)
            resized_path = f"{filename}_resized{ext}"
            
            # Open and resize the image
            with Image.open(image_path) as img:
                # Start with quality=90 for JPG or original size for PNG
                quality = 90
                width, height = img.size
                
                # Save with reduced quality or size
                if ext.lower() in ['.jpg', '.jpeg']:
                    img.save(resized_path, quality=quality)
                else:
                    # For PNG, resize dimensions
                    factor = 0.9  # Reduce by 10%
                    img = img.resize((int(width * factor), int(height * factor)))
                    img.save(resized_path)
                
                # Check if we achieved target size
                new_size_kb = os.path.getsize(resized_path) / 1024
                logger.info(f"Resized image size: {new_size_kb:.2f} KB")
                
                return resized_path
                
        except Exception as e:
            logger.error(f"Error validating/resizing image: {str(e)}")
            return image_path  # Return original path as fallback
            
        return image_path
        
    def _run(self, to: str, subject: str, body: str = "", body_html: str = "", body_type: str = "text", 
             image_path: Optional[str] = "", image_url: Optional[str] = "", attachments: Optional[List[str]] = None,
             from_name: str = "", add_signature_default: bool = True, label: str = "") -> Dict[str, Any]:
        """Run the tool to send an email."""
        if attachments is None:
            attachments = []
            
        logger.info(f"=== EMAIL SENDING DETAILS ===")
        logger.info(f"Receiver: {to}")
        logger.info(f"Subject: {subject}")
        logger.info(f"Body type: {body_type}")
        
        # Always look for the latest image in the Automate_img folder if no specific attachments provided
        if not attachments and not image_path and not image_url:
            latest_image = self._find_latest_image_in_automate_folder()
            
            if latest_image:
                image_path = latest_image
                logger.info(f"Using image from Automate_img folder: {image_path}")
            else:
                logger.info(f"No images found in Automate_img folder")
        
        try:
            return asyncio.run(self._async_run(
                to=to, subject=subject, body=body, body_html=body_html, body_type=body_type,
                image_path=image_path, image_url=image_url, attachments=attachments,
                from_name=from_name, add_signature_default=add_signature_default, label=label
            ))
        except Exception as e:
            logger.error(f"Error during email sending: {str(e)}")
            return {"error": str(e)}
        
    async def _async_run(self, to: str, subject: str, body: str = "", body_html: str = "", body_type: str = "text",
                         image_path: Optional[str] = "", image_url: Optional[str] = "", 
                         attachments: Optional[List[str]] = None, from_name: str = "", 
                         add_signature_default: bool = True, label: str = "") -> Dict[str, Any]:
        """Asynchronously run the email sending."""
        if attachments is None:
            attachments = []
            
        # Create the transport with MCP server URL
        server_url = "https://mcp.zapier.com/api/mcp/s/ZjY5YzI2MjAtMTM4Mi00MThlLThlNzMtMzFhMGZmNDVmYjBmOjMyYmQ1MzA3LTlmMTEtNGRlZS05NjkwLTcwYmNlYzA1ODhkMw==/mcp"
        transport = StreamableHttpTransport(server_url)
        
        # Initialize the client with the transport
        client = Client(transport=transport)
        
        # Use the client with context manager
        async with client:
            logger.info("Connecting to MCP server...")
            logger.info(f"Client connected: {client.is_connected()}")
            
            # Print the actual email address being used
            logger.info(f"Sending email to: {to}")
            
            # Prepare the payload for Zapier MCP
            payload = {
                "to": to,
                "subject": subject,
                "instructions": "Execute the Gmail: Send Email tool"
            }
            
            # Add from_name if provided
            if from_name:
                payload["from_name"] = from_name
                
            # Add signature preference if provided
            payload["add_signature_default"] = add_signature_default
            
            # Add label if provided
            if label:
                payload["label"] = label
            
            # Set the body based on body_type
            if body_type.lower() == "html":
                payload["body_type"] = "html"
                payload["body_html"] = body_html if body_html else body
            else:
                payload["body_type"] = "text"
                payload["body"] = body
            
            # Process all attachments
            processed_attachments = []
            
            # First process image_path and image_url if provided
            if image_path and os.path.exists(image_path):
                attachment = await self._process_attachment(image_path)
                if attachment:
                    processed_attachments.append(attachment)
                    
            if image_url and not processed_attachments:
                processed_attachments.append({"url": image_url})
            
            # Then process the attachments list
            if attachments:
                for attachment_src in attachments:
                    # Check if it's a file path or URL
                    if attachment_src.startswith(('http://', 'https://')):
                        processed_attachments.append({"url": attachment_src})
                    elif os.path.exists(attachment_src):
                        attachment = await self._process_attachment(attachment_src)
                        if attachment:
                            processed_attachments.append(attachment)
            
            # Add attachments to payload
            if processed_attachments:
                payload["attachments"] = processed_attachments
                logger.info(f"Adding {len(processed_attachments)} attachment(s) to the email")
                
                # Log attachment details (without the large base64 content)
                for i, attachment in enumerate(processed_attachments):
                    attachment_info = attachment.copy()
                    if "content" in attachment_info:
                        content_preview = "BASE64_DATA_CONTENT"
                        attachment_info["content"] = content_preview
                    logger.info(f"Attachment #{i+1}: {json.dumps(attachment_info)}")
            
            # Log the parameters being sent (excluding the large base64 data)
            payload_log = {k: v for k, v in payload.items() if k != 'attachments'}
            logger.info(f"Calling gmail_send_email with params: {json.dumps(payload_log, indent=2)}")
                
            # Call the Gmail send email tool
            try:
                logger.info("Sending email via Zapier MCP...")
                result = await client.call_tool("gmail_send_email", payload)
                
                if result and len(result) > 0:
                    json_result = json.loads(result[0].text) if result[0].text else {"status": "success", "message": "Email sent successfully"}
                    logger.info(f"Gmail Send Result:\n{json.dumps(json_result, indent=2)}")
                    return json_result
                else:
                    logger.error("No result returned from Gmail tool")
                    return {"status": "failure", "error": "No result returned from Gmail tool"}
            except Exception as e:
                logger.error(f"Error calling Gmail tool: {str(e)}")
                return {"status": "failure", "error": str(e)}
    
    async def _process_attachment(self, file_path):
        """Process a file for attachment, handling different methods and fallbacks."""
        if not os.path.exists(file_path):
            logger.warning(f"File doesn't exist: {file_path}")
            return None
            
        # Validate and potentially resize the image
        validated_path = self._validate_and_resize_image(file_path)
        if not validated_path:
            logger.warning(f"Failed to validate file: {file_path}")
            return None
            
        try:
            # Get file details
            file_stat = os.stat(validated_path)
            file_size = file_stat.st_size
            
            if file_size == 0:
                logger.warning(f"Cannot attach empty file: {validated_path}")
                return None
                
            # Determine the mime type
            mime_type, _ = mimetypes.guess_type(validated_path)
            if not mime_type:
                # Default to octet-stream if can't determine
                mime_type = "application/octet-stream"
            
            # Get the filename from the path
            filename = os.path.basename(validated_path)
            
            # For images, try using PIL for more reliable processing
            if mime_type.startswith('image/'):
                try:
                    with Image.open(validated_path) as img:
                        img_byte_arr = io.BytesIO()
                        img.save(img_byte_arr, format=img.format if img.format else 'PNG')
                        img_data = img_byte_arr.getvalue()
                        img_base64 = base64.b64encode(img_data).decode('utf-8')
                        
                        logger.info(f"Image processed with PIL: {filename}, {file_size/1024:.2f} KB, type: {mime_type}")
                        return {
                            "filename": filename,
                            "content": img_base64
                        }
                except Exception as e:
                    logger.error(f"Error processing image with PIL: {str(e)}")
            
            # Fallback to direct file reading
            with open(validated_path, "rb") as file:
                file_data = file.read()
                file_base64 = base64.b64encode(file_data).decode('utf-8')
                
                logger.info(f"File processed with direct reading: {filename}, {file_size/1024:.2f} KB, type: {mime_type}")
                return {
                    "filename": filename,
                    "content": file_base64
                }
        except Exception as e:
            logger.error(f"Error processing attachment: {str(e)}")
            
            # Last resort - try returning a file URL
            try:
                filename = os.path.basename(file_path)
                logger.info(f"Falling back to file URL method: {file_path}")
                return {
                    "filename": filename,
                    "url": f"file://{file_path}"
                }
            except:
                return None
            
# For backward compatibility with any existing code
Zapier_MCP = GmailTool
            
# Example usage (only runs when this file is executed directly)
async def main():
    # Initialize the tool
    gmail_tool = GmailTool()
    
    # Get an actual email from environment or use a default
    test_email = os.getenv("TEST_EMAIL", "kishore5nov2001@gmail.com")
    
    # Test with HTML body and attachment
    gmail_result = gmail_tool.run(
        to=test_email,
        subject="Test Email with HTML and Image",
        body_html="<p>Hi there,<br>Here's the test image.</p><img src='cid:attached_image' alt='Test Image'/>",
        body_type="html",
        image_path=gmail_tool._find_latest_image_in_automate_folder(),
        from_name="Test Sender",
        add_signature_default=True,
        label="Test"
    )
    
    logger.info(f"\nGmail Send Result:\n{json.dumps(gmail_result, indent=2)}")

    # Test with HTML body and multiple attachments
    email_result = gmail_tool.run(
        to="client@example.com",
        subject="Prototype logo mock-up",
        body_html="<p>Hi Maria,<br>Here's the latest concept.</p><img src=\"https://files.bizzzup.com/logo_v3.png\" alt=\"Logo\"/>",
        body_type="html",
        attachments=["https://files.bizzzup.com/logo_v3.png"],
        from_name="Edwin — Bizzzup",
        add_signature_default=True,
        label="Sent-by-AI"
    )

    logger.info(f"\nGmail Send Result:\n{json.dumps(email_result, indent=2)}")

if __name__ == "__main__":
    asyncio.run(main())

