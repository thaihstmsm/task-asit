"""
Google Gemini Service for natural language processing
"""
import os
from typing import Dict, Any, Optional
from pydantic import BaseModel
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

load_dotenv()

class GeminiConfig(BaseModel):
    """Configuration for Gemini API"""
    api_key: str
    model_name: str = "gemini-2.5-flash"
    temperature: float = 0.1
    max_tokens: Optional[int] = None

class GeminiService:
    """Service for interacting with Google Gemini AI"""
    
    def __init__(self, config: Optional[GeminiConfig] = None):
        if config is None:
            config = GeminiConfig(
                api_key=os.getenv("GOOGLE_API_KEY", "AIzaSyBcjeEqshe_XvBVO1b72UZnOHSUa8E80JI"),
                model_name=os.getenv("GEMINI_MODEL", "gemini-2.5-flashh"),
                temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.1"))
            )
        
        self.config = config
        self._setup_gemini()
    
    def _setup_gemini(self):
        """Setup Gemini API configuration"""
        genai.configure(api_key=self.config.api_key)
        self.model = genai.GenerativeModel(self.config.model_name)
        
        # LangChain integration
        self.langchain_model = ChatGoogleGenerativeAI(
            model=self.config.model_name,
            google_api_key=self.config.api_key,
            temperature=self.config.temperature,
            max_output_tokens=self.config.max_tokens
        )
    
    def extract_leave_request_info(self, message: str, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract leave request information from natural language message
        """
        prompt = self._build_extraction_prompt(message, current_state)
        
        try:
            response = self.model.generate_content(prompt)
            return self._parse_extraction_response(response.text)
        except Exception as e:
            print(f"Error calling Gemini API: {e}")
            return self._fallback_extraction(message, current_state)
    
    def _build_extraction_prompt(self, message: str, current_state: Dict[str, Any]) -> str:
        """Build prompt for information extraction"""
        from datetime import datetime, timedelta
        
        # Tính toán ngày mai và hôm nay
        current_date = datetime.now()
        tomorrow = current_date + timedelta(days=1)
        today = current_date
        
        return f"""
Bạn là một AI assistant chuyên xử lý yêu cầu nghỉ phép bằng tiếng Việt. Hãy trích xuất thông tin từ tin nhắn của người dùng.

Tin nhắn hiện tại: "{message}"

Trạng thái hiện tại: {current_state}

THÔNG TIN NGÀY HIỆN TẠI:
- Hôm nay: {today.strftime('%Y-%m-%d')}
- Ngày mai: {tomorrow.strftime('%Y-%m-%d')}
- Năm hiện tại: {current_date.year}
- Tháng hiện tại: {current_date.month}

Hãy trích xuất các thông tin sau (nếu có):
1. leave_days: Danh sách các ngày nghỉ (array of objects)
   - Mỗi ngày có: start_date (YYYY-MM-DD HH:MM), end_date (YYYY-MM-DD HH:MM), leave_type (ANNUAL/SICK/UNPAID)
   - Hỗ trợ nhiều ngày: "từ ngày 16 đến ngày 18", "ngày 16 và 17"
   - Format ngày: "ngày mai", "16 tháng 7", "16/7", "ngày 16"
   - Nếu thiếu tháng → lấy tháng hiện tại ({current_date.month})
   - Nếu thiếu năm → lấy năm hiện tại ({current_date.year})
   - Nếu không có giờ → lấy giờ làm việc chuẩn (09:00-17:00)
2. reason: Lý do nghỉ phép (chỉ lấy phần lý do, không bao gồm từ "lý do")

Trả về kết quả dưới dạng JSON:
{{
    "extracted_fields": {{
        "leave_days": [
            {{
                "start_date": "YYYY-MM-DD HH:MM",
                "end_date": "YYYY-MM-DD HH:MM", 
                "leave_type": "ANNUAL/SICK/UNPAID"
            }}
        ],
        "reason": "giá trị hoặc null"
    }},
    "confidence": 0.0-1.0,
    "missing_fields": ["danh sách các trường còn thiếu"],
    "next_question": "câu hỏi tiếp theo để thu thập thông tin còn thiếu"
}}

QUAN TRỌNG: 
- "ngày mai" phải là {tomorrow.strftime('%Y-%m-%d')}
- "hôm nay" phải là {today.strftime('%Y-%m-%d')}
- Sử dụng năm hiện tại ({current_date.year}) khi parse ngày tháng.

Chỉ trả về JSON, không có text khác.
"""
    
    def _parse_extraction_response(self, response: str) -> Dict[str, Any]:
        """Parse Gemini response into structured data"""
        try:
            import json
            # Clean response and extract JSON
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            
            parsed = json.loads(response.strip())
            return parsed
        except Exception as e:
            print(f"Error parsing Gemini response: {e}")
            return {
                "extracted_fields": {},
                "confidence": 0.0,
                "missing_fields": [],
                "next_question": "Không thể xử lý tin nhắn. Vui lòng thử lại."
            }
    
    def _fallback_extraction(self, message: str, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback extraction when Gemini fails"""
        # Sử dụng TimeParserService
        from .time_parser_service import TimeParserService
        
        extracted_fields = {}
        
        # Parse leave_days using TimeParserService
        time_parser = TimeParserService()
        parsed_days = time_parser.parse_dates_from_text(message)
        print(f"DEBUG: TimeParserService parsed_days - {parsed_days}")
        if parsed_days:
            # Convert to correct format
            leave_days = []
            for day_info in parsed_days:
                # Chỉ thêm leave_type nếu detect được
                leave_day = {
                    "start_date": f"{day_info['date']} {day_info['start_time']}",
                    "end_date": f"{day_info['date']} {day_info['end_time']}"
                }
                if day_info.get('leave_type'):
                    leave_day["leave_type"] = day_info['leave_type']
                
                leave_days.append(leave_day)
                print(f"DEBUG: Converted leave_day - {leave_day}")
            extracted_fields["leave_days"] = leave_days
        
        # Parse reason
        if "lý do" in message.lower():
            reason_start = message.lower().find("lý do") + len("lý do")
            reason = message[reason_start:].strip()
            if reason:
                extracted_fields["reason"] = reason
        
        # Determine missing fields
        all_fields = ["leave_days"]
        missing_fields = [field for field in all_fields if not extracted_fields.get(field)]
        
        # Generate next question
        if "leave_days" in missing_fields:
            next_question = "Vui lòng cho biết ngày bạn muốn nghỉ (VD: ngày mai, 16 tháng 7, từ ngày 16 đến 18)"
        else:
            next_question = "Vui lòng cung cấp thêm thông tin."
        
        return {
            "extracted_fields": extracted_fields,
            "confidence": 0.5,
            "missing_fields": missing_fields,
            "next_question": next_question
        }
    
    def generate_response(self, context: Dict[str, Any]) -> str:
        """Generate natural language response based on context"""
        prompt = f"""
Bạn là một AI assistant thân thiện. Dựa trên ngữ cảnh sau, hãy tạo câu trả lời phù hợp:

Ngữ cảnh: {context}

Hãy trả lời bằng tiếng Việt một cách tự nhiên và hữu ích.
"""
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating response: {e}")
            return "Xin lỗi, tôi gặp vấn đề khi xử lý yêu cầu của bạn."
