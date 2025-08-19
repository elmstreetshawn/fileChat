import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForSequenceClassification
import os
from typing import List, Optional
from config.settings import Settings

class ChatBot:
    """Handles AI model inference for question answering"""
    
    def __init__(self):
        self.settings = Settings()
        self.tokenizer = None
        self.model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.loaded_model_name = None  # Track which model is loaded
        
    def load_chat_model(self) -> bool:
        """Load the conversational AI model"""
        try:
            # Check if we need to reload due to model change
            if (self.loaded_model_name and 
                self.loaded_model_name != self.settings.CHAT_MODEL_NAME):
                print(f"Model changed from {self.loaded_model_name} to {self.settings.CHAT_MODEL_NAME}")
                self.model = None
                self.tokenizer = None
                self.loaded_model_name = None
            
            print(f"Loading chat model on {self.device}...")
            model_path = os.path.join(self.settings.MODELS_DIR, "chat_model")
            
            # Try to load from local cache first - but only if it matches current model
            cache_info_file = os.path.join(model_path, "model_info.txt")
            cache_valid = False
            
            if os.path.exists(model_path) and os.path.exists(cache_info_file):
                try:
                    with open(cache_info_file, 'r') as f:
                        cached_model_name = f.read().strip()
                    if cached_model_name == self.settings.CHAT_MODEL_NAME:
                        cache_valid = True
                except:
                    pass
            
            if cache_valid:
                self.tokenizer = AutoTokenizer.from_pretrained(model_path)
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_path,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    device_map="auto" if self.device == "cuda" else None
                )
                print("Loaded chat model from cache")
            else:
                # Download and cache the model
                print(f"Downloading {self.settings.CHAT_MODEL_NAME}...")
                self.tokenizer = AutoTokenizer.from_pretrained(self.settings.CHAT_MODEL_NAME)
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.settings.CHAT_MODEL_NAME,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    device_map="auto" if self.device == "cuda" else None
                )
                
                # Save to cache with model info
                os.makedirs(model_path, exist_ok=True)
                self.tokenizer.save_pretrained(model_path)
                self.model.save_pretrained(model_path)
                
                # Save model name to cache info
                with open(cache_info_file, 'w') as f:
                    f.write(self.settings.CHAT_MODEL_NAME)
                
                print(f"Downloaded and cached chat model: {self.settings.CHAT_MODEL_NAME}")
            
            # Add padding token if it doesn't exist
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            self.loaded_model_name = self.settings.CHAT_MODEL_NAME
            return True
            
        except Exception as e:
            print(f"Error loading chat model: {e}")
            return False
    
    def generate_response(self, question: str, context: str = "", conversation_history: List[str] = None) -> str:
        """Generate a response based on question and context"""
        try:
            if self.model is None or self.tokenizer is None:
                if not self.load_chat_model():
                    return "Sorry, I couldn't load the AI model. Please try again."
            
            # Prepare the prompt
            prompt = self._build_prompt(question, context, conversation_history)
            
            # Tokenize
            inputs = self.tokenizer.encode(prompt, return_tensors="pt", truncation=True, max_length=2048)
            if self.device == "cuda":
                inputs = inputs.to(self.device)
            
            # Create attention mask
            attention_mask = torch.ones_like(inputs)
            if self.device == "cuda":
                attention_mask = attention_mask.to(self.device)
            
            # Generate response
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    attention_mask=attention_mask,
                    max_length=inputs.shape[1] + self.settings.MAX_RESPONSE_LENGTH,
                    temperature=self.settings.TEMPERATURE,
                    top_p=self.settings.TOP_P,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    no_repeat_ngram_size=3
                )
            
            # Decode response
            response = self.tokenizer.decode(outputs[0][inputs.shape[1]:], skip_special_tokens=True)
            response = self._clean_response(response)
            
            return response if response else "I'm not sure how to answer that based on the document."
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return "Sorry, I encountered an error while generating a response."
    
    def _build_prompt(self, question: str, context: str = "", conversation_history: List[str] = None) -> str:
        """Build a proper prompt for the model"""
        
        # Different prompt strategies based on model type
        if "Llama" in self.settings.CHAT_MODEL_NAME:
            return self._build_llama_prompt(question, context, conversation_history)
        elif "Qwen" in self.settings.CHAT_MODEL_NAME:
            return self._build_qwen_prompt(question, context, conversation_history)
        elif "DialoGPT" in self.settings.CHAT_MODEL_NAME:
            return self._build_dialogpt_prompt(question, context, conversation_history)
        elif "Phi-3" in self.settings.CHAT_MODEL_NAME:
            return self._build_phi3_prompt(question, context, conversation_history)
        else:
            # Generic prompt format
            return self._build_generic_prompt(question, context, conversation_history)
    
    def _build_llama_prompt(self, question: str, context: str, conversation_history: List[str] = None) -> str:
        """Build prompt for Llama 3.2 model"""
        system_message = """You are a helpful AI assistant that answers questions based on the provided document context. 
Be accurate, concise, and only use information from the context. If the answer isn't in the context, say so clearly."""
        
        if context:
            user_message = f"""Document context:
{context}

Question: {question}

Please answer the question based only on the information provided in the document context above."""
        else:
            user_message = question
        
        prompt = f"""<|begin_of_text|><|start_header_id|>system<|end_header_id|>

{system_message}<|eot_id|><|start_header_id|>user<|end_header_id|>

{user_message}<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
        return prompt
    
    def _build_qwen_prompt(self, question: str, context: str, conversation_history: List[str] = None) -> str:
        """Build prompt for Qwen 2.5 model"""
        system_message = """You are a helpful AI assistant that answers questions based on the provided document context. 
Be accurate, concise, and only use information from the context. If the answer isn't in the context, say so clearly."""
        
        if context:
            user_message = f"""Document context:
{context}

Question: {question}

Please answer the question based only on the information provided in the document context above."""
        else:
            user_message = question
        
        prompt = f"""<|im_start|>system
{system_message}<|im_end|>
<|im_start|>user
{user_message}<|im_end|>
<|im_start|>assistant
"""
        return prompt
    
    def _build_phi3_prompt(self, question: str, context: str, conversation_history: List[str] = None) -> str:
        """Build prompt for Phi-3 model"""
        system_message = """You are a helpful AI assistant that answers questions based on the provided document context. 
Be accurate, concise, and only use information from the context. If the answer isn't in the context, say so."""
        
        prompt_parts = [f"<|system|>\n{system_message}<|end|>"]
        
        if context:
            prompt_parts.append(f"<|user|>\nDocument context:\n{context}\n\nQuestion: {question}<|end|>")
        else:
            prompt_parts.append(f"<|user|>\n{question}<|end|>")
        
        prompt_parts.append("<|assistant|>")
        
        return "\n".join(prompt_parts)
    
    def _build_dialogpt_prompt(self, question: str, context: str, conversation_history: List[str] = None) -> str:
        """Build prompt for DialoGPT model"""
        prompt_parts = []
        
        # Better instruction for DialoGPT
        if context:
            prompt_parts.append(f"Document: {context[:1200]}")
            prompt_parts.append(f"Question: {question}")
            prompt_parts.append("Answer based on the document:")
        else:
            prompt_parts.append(f"Question: {question}")
            prompt_parts.append("Answer:")
        
        return " ".join(prompt_parts)
    
    def _build_generic_prompt(self, question: str, context: str, conversation_history: List[str] = None) -> str:
        """Generic prompt builder"""
        prompt = f"""Answer the following question based on the provided context.
        
Context: {context[:1500] if context else 'No specific context provided.'}

Question: {question}

Answer:"""
        return prompt
    
    def _clean_response(self, response: str) -> str:
        """Clean and format the model response"""
        # Remove common artifacts
        response = response.strip()
        
        # Remove special tokens that might leak through
        special_tokens = ['<|eot_id|>', '<|im_end|>', '<|end|>', '<|assistant|>', '<|user|>', '<|system|>']
        for token in special_tokens:
            response = response.replace(token, '')
        
        # Remove incomplete sentences at the end
        sentences = response.split('.')
        if len(sentences) > 1 and len(sentences[-1].strip()) < 10:
            response = '.'.join(sentences[:-1]) + '.'
        
        # Remove repetitive patterns
        lines = response.split('\n')
        cleaned_lines = []
        prev_line = ""
        
        for line in lines:
            line = line.strip()
            if line and line != prev_line:  # Avoid repeated lines
                cleaned_lines.append(line)
                prev_line = line
        
        result = '\n'.join(cleaned_lines)
        
        # If response is empty or too short, provide a fallback
        if not result or len(result.strip()) < 10:
            return "I'm not sure how to answer that based on the document context provided."
        
        return result
    
    def get_model_info(self) -> dict:
        """Get information about the loaded model"""
        return {
            "model_name": self.settings.CHAT_MODEL_NAME,
            "device": self.device,
            "loaded": self.model is not None,
            "cuda_available": torch.cuda.is_available(),
            "model_size": "Unknown"  # Could implement model parameter counting
        }

# Example usage and testing
if __name__ == "__main__":
    chatbot = ChatBot()
    
    # Test model loading
    if chatbot.load_chat_model():
        print("Model loaded successfully!")
        
        # Test question answering
        context = "Machine learning is a subset of artificial intelligence that focuses on algorithms that can learn from data."
        question = "What is machine learning?"
        
        response = chatbot.generate_response(question, context)
        print(f"Question: {question}")
        print(f"Response: {response}")
        
        # Test model info
        info = chatbot.get_model_info()
        print(f"Model info: {info}")
    else:
        print("Failed to load model")
