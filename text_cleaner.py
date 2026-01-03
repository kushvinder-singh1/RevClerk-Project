import re
from typing import List


class TextCleaner:
    
    FILLER_WORDS = [
        "uh", "um", "er", "ah", "hmm",
        "you know", "like", "I mean", "sort of", "kind of",
        "well", "so", "actually", "basically", "literally"
    ]
    
    def __init__(self):
        filler_patterns = []
        for word in self.FILLER_WORDS:
            pattern = r'\b' + re.escape(word) + r'\b'
            filler_patterns.append(pattern)
        
        pattern_string = '|'.join(filler_patterns)
        self.filler_regex = re.compile(pattern_string, re.IGNORECASE)
    
    def clean(self, text: str) -> str:
        if text == None:
            return text
        if text.strip() == "":
            return text
        
        text = re.sub(r'\s+', ' ', text)
        text = self._remove_fillers(text)
        text = self._fix_broken_sentences(text)
        text = self._remove_repetition(text)
        text = self._normalize_punctuation(text)
        text = text.strip()
        
        return text
    
    def _remove_fillers(self, text: str) -> str:
        text = self.filler_regex.sub('', text)
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def _fix_broken_sentences(self, text: str) -> str:
        text = re.sub(r'\.\s+([a-z])', r'. \1', text)
        text = re.sub(r'([.!?])([A-Za-z])', r'\1 \2', text)
        text = re.sub(r'\.{2,}', '.', text)
        return text
    
    def _remove_repetition(self, text: str) -> str:
        sentences = re.split(r'([.!?]+)', text)
        cleaned_sentences = []
        seen_phrases = set()
        
        i = 0
        while i < len(sentences) - 1:
            if i + 1 < len(sentences):
                sentence = sentences[i] + sentences[i + 1]
                sentence = sentence.strip()
                if sentence == "":
                    i = i + 2
                    continue
                
                normalized = re.sub(r'[^\w\s]', '', sentence.lower())
                words = normalized.split()
                
                if len(words) > 3:
                    first_five_words = words[0:5]
                    key_phrase = ' '.join(first_five_words)
                    if key_phrase not in seen_phrases:
                        cleaned_sentences.append(sentence)
                        seen_phrases.add(key_phrase)
                        if len(seen_phrases) > 10:
                            seen_phrases.pop()
                else:
                    cleaned_sentences.append(sentence)
            i = i + 2
        
        result = ' '.join(cleaned_sentences)
        return result
    
    def _normalize_punctuation(self, text: str) -> str:
        text = re.sub(r'\s+([,.!?;:])', r'\1', text)
        text = re.sub(r'([,.!?;:])([A-Za-z])', r'\1 \2', text)
        return text
