import json
import re
from typing import Dict, List, Optional
import google.generativeai as genai
from config import LLM_MODEL, LLM_API_KEY, MAX_RETRIES


class LLMAnalyzer:
    
    def __init__(self):
        if LLM_API_KEY == "":
            raise ValueError("GEMINI_API_KEY not set. Please set it in .env file or environment.")
        
        genai.configure(api_key=LLM_API_KEY)
        self.model_name = LLM_MODEL
    
    def clean_transcript(self, text: str) -> str:
        prompt = """You are a transcript cleaning assistant.

Clean the following meeting transcript by:
- Removing filler words and repetitions (uh, um, you know, like, etc.)
- Correcting obvious grammar issues
- Keeping meaning and intent unchanged

Do not summarize or remove important content.
Return cleaned text only.

Transcript:
{transcript}
"""
        
        try:
            full_prompt = prompt.format(transcript=text)
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(full_prompt)
            content = response.text
            content = content.strip()
            return content
        except Exception as e:
            error_msg = "Warning: LLM cleaning failed: " + str(e) + ". Using original text."
            print(error_msg)
            return text
    
    def analyze_chunk(self, chunk_text: str) -> Dict:
        prompt = """You are an AI meeting assistant.

From the transcript below, extract:
1. A short summary (2-3 sentences)
2. Key discussion points (bullet points)
3. Action items with task, owner, and due date

Rules:
- Do not invent information
- Only assign owners if clearly stated or strongly implied in the transcript
- Use "TBD" if no due date is mentioned
- Use "Unassigned" if owner is unclear
- Return ONLY valid JSON in this exact format:
{{
  "summary": "Short summary text",
  "discussion_points": ["Point 1", "Point 2"],
  "action_items": [
    {{
      "task": "Task description",
      "owner": "Name or Unassigned",
      "due_date": "Date or TBD"
    }}
  ]
}}

Transcript:
{chunk}
"""
        
        attempt = 0
        while attempt < MAX_RETRIES:
            try:
                full_prompt = prompt.format(chunk=chunk_text)
                model = genai.GenerativeModel(self.model_name)
                generation_config = genai.GenerationConfig(
                    temperature=0.2,
                    response_mime_type="application/json"
                )
                response = model.generate_content(full_prompt, generation_config=generation_config)
                
                content = response.text
                content = content.strip()
                
                result = json.loads(content)
                
                if isinstance(result, dict) == False:
                    raise ValueError("Response is not a dictionary")
                
                if "summary" not in result:
                    result["summary"] = ""
                if "discussion_points" not in result:
                    result["discussion_points"] = []
                if "action_items" not in result:
                    result["action_items"] = []
                
                for item in result["action_items"]:
                    if isinstance(item, dict) == False:
                        continue
                    if "task" not in item:
                        item["task"] = ""
                    if "owner" not in item:
                        item["owner"] = "Unassigned"
                    if "due_date" not in item:
                        item["due_date"] = "TBD"
                
                return result
                
            except json.JSONDecodeError as e:
                json_match = re.search(r'\{.*\}', content, re.DOTALL)
                if json_match != None:
                    try:
                        json_str = json_match.group()
                        result = json.loads(json_str)
                        return result
                    except:
                        pass
                
                if attempt < MAX_RETRIES - 1:
                    attempt = attempt + 1
                    continue
                warning_msg = "Warning: Failed to parse JSON response after " + str(MAX_RETRIES) + " attempts"
                print(warning_msg)
                return self._create_empty_result()
                
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    attempt = attempt + 1
                    continue
                warning_msg = "Warning: LLM analysis failed: " + str(e)
                print(warning_msg)
                return self._create_empty_result()
            
            attempt = attempt + 1
        
        return self._create_empty_result()
    
    def aggregate_results(self, chunk_results: List[Dict]) -> Dict:
        if len(chunk_results) == 0:
            return self._create_empty_result()
        
        if len(chunk_results) == 1:
            summary = chunk_results[0].get("summary", "")
            discussion_points = chunk_results[0].get("discussion_points", [])
            action_items = chunk_results[0].get("action_items", [])
            return self.format_final_result(summary, discussion_points, action_items)
        
        summaries = []
        for r in chunk_results:
            summary = r.get("summary", "")
            if summary != "":
                summaries.append(summary)
        
        combined_summary = " ".join(summaries)
        
        all_discussion_points = []
        for result in chunk_results:
            points = result.get("discussion_points", [])
            if isinstance(points, list):
                for point in points:
                    all_discussion_points.append(point)
        
        all_action_items = []
        for result in chunk_results:
            items = result.get("action_items", [])
            if isinstance(items, list):
                for item in items:
                    all_action_items.append(item)
        
        prompt = """You are an AI meeting analyst.

Combine the following partial summaries into one final result.
Remove duplicates and merge related items.

Produce:
- Executive summary (concise, high-level overview)
- Key discussion points (deduplicated, merged related points)
- Action items (deduplicated, task, owner, due_date)

Rules:
- Do not invent information
- Remove duplicates
- Merge related discussion points
- Keep only unique action items
- Return ONLY valid JSON in this exact format:
{{
  "executive_summary": "High-level summary",
  "key_discussion_points": ["Point 1", "Point 2"],
  "action_items": [
    {{
      "task": "Task description",
      "owner": "Name or Unassigned",
      "due_date": "Date or TBD"
    }}
  ]
}}

Partial Summaries:
{summaries}

Discussion Points:
{discussion_points}

Action Items:
{action_items}
"""
        
        summaries_text = ""
        for i in range(len(summaries)):
            if i > 0:
                summaries_text = summaries_text + "\n"
            summaries_text = summaries_text + "- " + summaries[i]
        
        discussion_text = ""
        limit = 50
        if len(all_discussion_points) < limit:
            limit = len(all_discussion_points)
        for i in range(limit):
            if i > 0:
                discussion_text = discussion_text + "\n"
            discussion_text = discussion_text + "- " + all_discussion_points[i]
        
        action_items_text = ""
        limit = 50
        if len(all_action_items) < limit:
            limit = len(all_action_items)
        for i in range(limit):
            if i > 0:
                action_items_text = action_items_text + "\n"
            item = all_action_items[i]
            task = item.get('task', '')
            owner = item.get('owner', 'Unassigned')
            due_date = item.get('due_date', 'TBD')
            action_items_text = action_items_text + "- " + task + " (Owner: " + owner + ", Due: " + due_date + ")"
        
        try:
            full_prompt = prompt.format(
                summaries=summaries_text,
                discussion_points=discussion_text,
                action_items=action_items_text
            )
            model = genai.GenerativeModel(self.model_name)
            generation_config = genai.GenerationConfig(
                temperature=0.2,
                response_mime_type="application/json"
            )
            response = model.generate_content(full_prompt, generation_config=generation_config)
            
            content = response.text
            content = content.strip()
            result = json.loads(content)
            
            executive_summary = result.get("executive_summary", combined_summary)
            key_discussion_points = result.get("key_discussion_points", [])
            action_items = result.get("action_items", [])
            
            return self.format_final_result(executive_summary, key_discussion_points, action_items)
            
        except Exception as e:
            error_msg = "Warning: LLM aggregation failed: " + str(e) + ". Using simple merge."
            print(error_msg)
            return self._simple_aggregate(
                combined_summary,
                all_discussion_points,
                all_action_items
            )
    
    def _simple_aggregate(self, summary: str, discussion_points: List[str], action_items: List[Dict]) -> Dict:
        unique_points = []
        seen = set()
        for point in discussion_points:
            normalized = point.lower()
            normalized = normalized.strip()
            if normalized != "":
                if normalized not in seen:
                    unique_points.append(point)
                    seen.add(normalized)
        
        unique_items = []
        seen_tasks = set()
        for item in action_items:
            task = item.get("task", "")
            task = task.lower()
            task = task.strip()
            if task != "":
                if task not in seen_tasks:
                    unique_items.append(item)
                    seen_tasks.add(task)
        
        return self.format_final_result(summary, unique_points, unique_items)
    
    def format_final_result(self, summary: str, discussion_points: List[str], action_items: List[Dict]) -> Dict:
        formatted_items = []
        for item in action_items:
            if isinstance(item, dict):
                new_item = {}
                new_item["task"] = item.get("task", "")
                new_item["owner"] = item.get("owner", "Unassigned")
                new_item["due_date"] = item.get("due_date", "TBD")
                formatted_items.append(new_item)
        
        result = {}
        if summary == "":
            result["executive_summary"] = "No summary available."
        else:
            result["executive_summary"] = summary
        
        if len(discussion_points) == 0:
            result["key_discussion_points"] = []
        else:
            result["key_discussion_points"] = discussion_points
        
        if len(formatted_items) == 0:
            result["action_items"] = []
        else:
            result["action_items"] = formatted_items
        
        return result
    
    def _create_empty_result(self) -> Dict:
        result = {}
        result["summary"] = ""
        result["discussion_points"] = []
        result["action_items"] = []
        return result
