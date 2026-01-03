# AI Meeting Assistant

An AI-powered system that converts raw meeting transcripts into concise summaries, key discussion points, and actionable items with owners and due dates.

## Features

- **Text Cleaning**: Removes filler words, fixes grammar, and normalizes noisy transcripts
- **Smart Chunking**: Handles long transcripts by splitting into manageable chunks
- **LLM Analysis**: Extracts summaries, discussion points, and action items using structured prompts
- **Aggregation**: Combines chunk results and removes duplicates
- **Structured Output**: Returns clean JSON with executive summary, discussion points, and action items

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
Create a `.env` file in the project root:
```
OPENAI_API_KEY=your_api_key_here
LLM_MODEL=Gemini-2.5 pro
```

## Usage

### Command Line

```bash
python pipeline.py <transcript_file.txt> [output_file.json]
```

Example:
```bash
python pipeline.py example_transcript.txt output.json
```

### Python API

```python
from pipeline import MeetingAssistantPipeline

pipeline = MeetingAssistantPipeline()
result = pipeline.process("meeting.txt", "output.json")

print(result["executive_summary"])
for item in result["action_items"]:
    print(f"{item['task']} - {item['owner']} - {item['due_date']}")
```

## Output Format

The system generates a JSON file with the following structure:

```json
{
  "executive_summary": "High-level summary of the meeting",
  "key_discussion_points": [
    "Point 1",
    "Point 2"
  ],
  "action_items": [
    {
      "task": "Task description",
      "owner": "Name or Unassigned",
      "due_date": "Date or TBD"
    }
  ]
}
```

## Configuration

Edit `config.py` to customize:

- **LLM Model**: Change `LLM_MODEL` to use different models
- **Chunking**: Adjust `CHUNK_SIZE_TOKENS` and `CHUNK_OVERLAP_TOKENS`
- **Processing**: Enable/disable cleaning and chunking
- **Output Format**: Choose JSON or Markdown

## Processing Pipeline

1. **Transcript Ingestion**: Reads raw .txt file
2. **Cleaning & Normalization**: Removes filler words, fixes grammar
3. **Chunking**: Splits long transcripts into ~1500 token chunks
4. **Chunk Analysis**: LLM extracts summary, points, and actions per chunk
5. **Aggregation**: Combines and deduplicates results
6. **Output**: Generates structured JSON

## Error Handling

- Empty transcripts return minimal summary
- Missing owners default to "Unassigned"
- Missing due dates default to "TBD"
- Very short transcripts skip chunking
- LLM failures fall back to rule-based processing

## Requirements

- Python 3.8+
- OpenAI API key
- Internet connection (for LLM API calls)

## Project Structure

```
.
├── pipeline.py           # Main orchestrator
├── text_cleaner.py       # Text cleaning module
├── chunker.py            # Chunking module
├── llm_analyzer.py       # LLM analysis module
├── config.py             # Configuration
├── requirements.txt      # Dependencies
├── example_transcript.txt # Example input
└── README.md             # This file
```

## Notes

- The system is designed to avoid hallucination by only extracting information present in the transcript
- Owners are only assigned if clearly stated or strongly implied
- Action items are deduplicated across chunks
- The pipeline stores intermediate results for debugging

