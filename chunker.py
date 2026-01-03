import tiktoken
from typing import List
from config import CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS, MIN_CHUNK_SIZE


class TranscriptChunker:
    
    def __init__(self, model: str = "gpt-4o-mini"):
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            self.encoding = tiktoken.get_encoding("cl100k_base")
    
    def chunk(self, text: str) -> List[str]:
        if text == None:
            return []
        if text.strip() == "":
            return []
        
        tokens = self.encoding.encode(text)
        total_tokens = len(tokens)
        
        if total_tokens <= CHUNK_SIZE_TOKENS:
            result = [text]
            return result
        
        if total_tokens < MIN_CHUNK_SIZE:
            result = [text]
            return result
        
        chunks = []
        start_idx = 0
        
        while start_idx < total_tokens:
            end_idx = start_idx + CHUNK_SIZE_TOKENS
            if end_idx > total_tokens:
                end_idx = total_tokens
            
            chunk_tokens = tokens[start_idx:end_idx]
            
            if end_idx < total_tokens:
                overlap_start = end_idx - CHUNK_OVERLAP_TOKENS
                if overlap_start < start_idx:
                    overlap_start = start_idx
                
                overlap_tokens = tokens[overlap_start:end_idx]
                overlap_text = self.encoding.decode(overlap_tokens)
                
                last_period = overlap_text.rfind('.')
                last_exclamation = overlap_text.rfind('!')
                last_question = overlap_text.rfind('?')
                last_newline = overlap_text.rfind('\n')
                
                break_points = []
                break_points.append(last_period)
                break_points.append(last_exclamation)
                break_points.append(last_question)
                break_points.append(last_newline)
                
                valid_breaks = []
                threshold = len(overlap_text) * 0.3
                for bp in break_points:
                    if bp > threshold:
                        valid_breaks.append(bp)
                
                if len(valid_breaks) > 0:
                    best_break = valid_breaks[0]
                    for bp in valid_breaks:
                        if bp > best_break:
                            best_break = bp
                    
                    break_text = overlap_text[0:best_break + 1]
                    break_tokens = self.encoding.encode(break_text)
                    break_token_offset = len(break_tokens)
                    end_idx = overlap_start + break_token_offset
            
            chunk_tokens = tokens[start_idx:end_idx]
            chunk_text = self.encoding.decode(chunk_tokens)
            
            if chunk_text.strip() != "":
                chunks.append(chunk_text.strip())
            
            if end_idx >= total_tokens:
                break
            start_idx = end_idx - CHUNK_OVERLAP_TOKENS
        
        return chunks
    
    def count_tokens(self, text: str) -> int:
        tokens = self.encoding.encode(text)
        count = len(tokens)
        return count
