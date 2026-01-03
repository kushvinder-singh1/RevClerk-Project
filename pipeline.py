import json
import sys
from pathlib import Path
from typing import Dict, Optional
from text_cleaner import TextCleaner
from chunker import TranscriptChunker
from llm_analyzer import LLMAnalyzer
from config import ENABLE_CLEANING, ENABLE_CHUNKING, OUTPUT_FORMAT


class MeetingAssistantPipeline:
    
    def __init__(self):
        self.cleaner = TextCleaner()
        self.chunker = TranscriptChunker()
        self.analyzer = LLMAnalyzer()
    
    def process(self, transcript_path: str, output_path: Optional[str] = None) -> Dict:
        print("Reading transcript from: " + transcript_path)
        transcript_text = self._read_transcript(transcript_path)
        
        if transcript_text == None:
            return self._create_empty_result("Transcript file is empty or could not be read.")
        if transcript_text.strip() == "":
            return self._create_empty_result("Transcript file is empty or could not be read.")
        
        if ENABLE_CLEANING == True:
            print("Cleaning transcript...")
            cleaned_text = self.cleaner.clean(transcript_text)
        else:
            cleaned_text = transcript_text
        
        chunks = []
        if ENABLE_CHUNKING == True:
            print("Chunking transcript...")
            chunks = self.chunker.chunk(cleaned_text)
            num_chunks = len(chunks)
            print("Split into " + str(num_chunks) + " chunk(s)")
        else:
            chunks = [cleaned_text]
        
        print("Analyzing chunks...")
        chunk_results = []
        chunk_number = 1
        for chunk in chunks:
            print("  Processing chunk " + str(chunk_number) + "/" + str(len(chunks)) + "...")
            result = self.analyzer.analyze_chunk(chunk)
            chunk_results.append(result)
            chunk_number = chunk_number + 1
        
        print("Aggregating results...")
        if len(chunk_results) > 1:
            final_result = self.analyzer.aggregate_results(chunk_results)
        else:
            summary = chunk_results[0].get("summary", "")
            discussion_points = chunk_results[0].get("discussion_points", [])
            action_items = chunk_results[0].get("action_items", [])
            final_result = self.analyzer.format_final_result(summary, discussion_points, action_items)
        
        if output_path != None:
            self._save_output(final_result, output_path)
            print("Output saved to: " + output_path)
        
        return final_result
    
    def _read_transcript(self, file_path: str) -> str:
        try:
            path = Path(file_path)
            if path.exists() == False:
                error_msg = "Transcript file not found: " + file_path
                raise FileNotFoundError(error_msg)
            
            file = open(path, 'r', encoding='utf-8')
            content = file.read()
            file.close()
            return content
        except Exception as e:
            error_msg = "Error reading transcript: " + str(e)
            print(error_msg)
            return ""
    
    def _save_output(self, result: Dict, output_path: str):
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if OUTPUT_FORMAT == "json":
            file = open(path, 'w', encoding='utf-8')
            json.dump(result, file, indent=2, ensure_ascii=False)
            file.close()
        else:
            file = open(path, 'w', encoding='utf-8')
            file.write("# Meeting Summary\n\n")
            file.write("## Executive Summary\n\n")
            executive_summary = result.get("executive_summary", "")
            file.write(executive_summary + "\n\n")
            file.write("## Key Discussion Points\n\n")
            discussion_points = result.get("key_discussion_points", [])
            for point in discussion_points:
                file.write("- " + point + "\n")
            file.write("\n## Action Items\n\n")
            action_items = result.get("action_items", [])
            for item in action_items:
                task = item.get('task', '')
                file.write("- **" + task + "**\n")
                owner = item.get('owner', 'Unassigned')
                file.write("  - Owner: " + owner + "\n")
                due_date = item.get('due_date', 'TBD')
                file.write("  - Due Date: " + due_date + "\n\n")
            file.close()
    
    def _create_empty_result(self, message: str = "") -> Dict:
        result = {}
        if message == "":
            result["executive_summary"] = "No summary available."
        else:
            result["executive_summary"] = message
        result["key_discussion_points"] = []
        result["action_items"] = []
        return result


def main():
    if len(sys.argv) < 2:
        print("Usage: python pipeline.py <transcript_file.txt> [output_file.json]")
        sys.exit(1)
    
    transcript_path = sys.argv[1]
    output_path = None
    if len(sys.argv) > 2:
        output_path = sys.argv[2]
    
    if output_path == None:
        path_obj = Path(transcript_path)
        transcript_name = path_obj.stem
        output_path = transcript_name + "_summary.json"
    
    pipeline = MeetingAssistantPipeline()
    result = pipeline.process(transcript_path, output_path)
    
    print("\n" + "="*60)
    print("MEETING SUMMARY")
    print("="*60)
    print("\nExecutive Summary:")
    executive_summary = result.get("executive_summary", "")
    print(executive_summary)
    print("\nKey Discussion Points:")
    discussion_points = result.get("key_discussion_points", [])
    for point in discussion_points:
        print("  • " + point)
    print("\nAction Items:")
    action_items = result.get("action_items", [])
    for item in action_items:
        task = item.get('task', '')
        print("  • " + task)
        owner = item.get('owner', 'Unassigned')
        due_date = item.get('due_date', 'TBD')
        print("    Owner: " + owner + ", Due: " + due_date)
    print("="*60)


if __name__ == "__main__":
    main()
