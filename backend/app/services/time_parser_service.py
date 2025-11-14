"""
Time Parser Service for intelligent date/time parsing
"""
from datetime import datetime, timedelta
import re
from typing import List, Dict, Any, Optional
from dateutil import parser as date_parser


class TimeParserService:
    """Service để parse thời gian thông minh từ text tiếng Việt"""
    
    def __init__(self):
        self.current_date = datetime.now()
        self._work_schedule = None
    
    def _get_work_schedule(self):
        """Lấy giờ làm việc từ DB"""
        if self._work_schedule is None:
            try:
                from infrastructure.db import SessionLocal
                from infrastructure.db.models import WorkSchedule
                
                db = SessionLocal()
                try:
                    work_schedule = db.query(WorkSchedule).first()
                    if work_schedule:
                        self._work_schedule = {
                            'start_time': work_schedule.start_time,
                            'end_time': work_schedule.end_time
                        }
                    else:
                        self._work_schedule = {'start_time': '09:00', 'end_time': '17:00'}
                finally:
                    db.close()
            except Exception as e:
                print(f"Error getting work schedule: {e}")
                self._work_schedule = {'start_time': '09:00', 'end_time': '17:00'}
        
        return self._work_schedule
    
    def parse_dates_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Parse nhiều ngày từ text với format linh hoạt
        Returns: List of dicts with date, start_time, end_time, leave_type
        """
        text_lower = text.lower()
        dates = []
        
        # Pattern cho các format ngày tháng
        patterns = [
            # "ngày mai", "hôm nay"
            (r'ngày mai', self._get_tomorrow),
            (r'hôm nay', self._get_today),
            
            # "ngày 16 tháng 7", "16 tháng 7"
            (r'ngày (\d{1,2})\s+tháng\s+(\d{1,2})', self._parse_day_month),
            (r'(\d{1,2})\s+tháng\s+(\d{1,2})', self._parse_day_month),
            
            # "16/7", "16-7"
            (r'(\d{1,2})[/-](\d{1,2})', self._parse_day_month),
            
            # "ngày 16" (lấy tháng hiện tại)
            (r'ngày (\d{1,2})', self._parse_day_only),
            (r'(\d{1,2})', self._parse_day_only),
            
            # "từ ngày 16 đến ngày 18"
            (r'từ ngày (\d{1,2})\s+đến\s+ngày (\d{1,2})', self._parse_date_range),
            (r'(\d{1,2})\s+đến\s+(\d{1,2})', self._parse_date_range),
        ]
        
        for pattern, handler in patterns:
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                try:
                    result = handler(match, text)
                    if result:
                        if isinstance(result, list):
                            dates.extend(result)
                        else:
                            dates.append(result)
                except Exception as e:
                    print(f"Error parsing date pattern {pattern}: {e}")
                    continue
        
        # Loại bỏ duplicates và sort theo ngày
        unique_dates = []
        seen_dates = set()
        for date_info in dates:
            date_key = date_info['date']
            if date_key not in seen_dates:
                seen_dates.add(date_key)
                unique_dates.append(date_info)
        
        return sorted(unique_dates, key=lambda x: x['date'])
    
    def _get_tomorrow(self, match, text: str) -> Dict[str, Any]:
        """Parse "ngày mai" """
        current_date = datetime.now()
        tomorrow = current_date + timedelta(days=1)
        work_schedule = self._get_work_schedule()
        result = {
            'date': tomorrow.strftime('%Y-%m-%d'),
            'start_time': work_schedule['start_time'],
            'end_time': work_schedule['end_time'],
            'leave_type': self._detect_leave_type_from_context(text)
        }
        print(f"DEBUG: Parsed 'ngày mai' -> {result}")
        return result
    
    def _get_today(self, match, text: str) -> Dict[str, Any]:
        """Parse "hôm nay" """
        current_date = datetime.now()
        work_schedule = self._get_work_schedule()
        return {
            'date': current_date.strftime('%Y-%m-%d'),
            'start_time': work_schedule['start_time'],
            'end_time': work_schedule['end_time'],
            'leave_type': self._detect_leave_type_from_context(text)
        }
    
    def _parse_day_month(self, match, text: str) -> Dict[str, Any]:
        """Parse "ngày 16 tháng 7" hoặc "16/7" """
        day = int(match.group(1))
        month = int(match.group(2))
        current_date = datetime.now()
        year = current_date.year
        
        # Nếu tháng đã qua trong năm hiện tại, lấy năm tiếp theo
        if month < current_date.month:
            year += 1
        
        try:
            date_obj = datetime(year, month, day)
            work_schedule = self._get_work_schedule()
            return {
                'date': date_obj.strftime('%Y-%m-%d'),
                'start_time': work_schedule['start_time'],
                'end_time': work_schedule['end_time'],
                'leave_type': self._detect_leave_type_from_context(text)
            }
        except ValueError:
            return None
    
    def _parse_day_only(self, match, text: str) -> Dict[str, Any]:
        """Parse "ngày 16" (lấy tháng hiện tại) """
        day = int(match.group(1))
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
        
        try:
            date_obj = datetime(year, month, day)
            work_schedule = self._get_work_schedule()
            return {
                'date': date_obj.strftime('%Y-%m-%d'),
                'start_time': work_schedule['start_time'],
                'end_time': work_schedule['end_time'],
                'leave_type': self._detect_leave_type_from_context(text)
            }
        except ValueError:
            return None
    
    def _parse_date_range(self, match, text: str) -> List[Dict[str, Any]]:
        """Parse "từ ngày 16 đến ngày 18" """
        start_day = int(match.group(1))
        end_day = int(match.group(2))
        current_date = datetime.now()
        month = current_date.month
        year = current_date.year
        
        dates = []
        leave_type = self._detect_leave_type_from_context(text)
        work_schedule = self._get_work_schedule()
        
        for day in range(start_day, end_day + 1):
            try:
                date_obj = datetime(year, month, day)
                dates.append({
                    'date': date_obj.strftime('%Y-%m-%d'),
                    'start_time': work_schedule['start_time'],
                    'end_time': work_schedule['end_time'],
                    'leave_type': leave_type
                })
            except ValueError:
                continue
        
        return dates
    
    def _detect_leave_type_from_context(self, text: str) -> str:
        """Detect loại phép từ context"""
        text_lower = text.lower()
        
        # Kiểm tra "không lương" trước vì có thể chứa từ "nghỉ phép"
        if any(kw in text_lower for kw in ["nghỉ không lương", "phép không lương", "không lương"]):
            return "UNPAID"
        elif any(kw in text_lower for kw in ["nghỉ ốm", "phép ốm", "ốm", "bệnh", "cảm"]):
            return "SICK"
        elif any(kw in text_lower for kw in ["nghỉ phép năm", "phép năm", "nghỉ phép"]):
            return "ANNUAL"
        else:
            return None  # Không detect được, để user chọn
    
    def parse_time_range(self, text: str) -> Optional[Dict[str, str]]:
        """Parse thời gian cụ thể như "từ 9h đến 17h" """
        text_lower = text.lower()
        
        # Pattern cho thời gian
        time_patterns = [
            r'(\d{1,2})h\s*đến\s*(\d{1,2})h',
            r'(\d{1,2}):(\d{2})\s*đến\s*(\d{1,2}):(\d{2})',
            r'từ\s*(\d{1,2})h\s*đến\s*(\d{1,2})h',
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, text_lower)
            if match:
                if ':' in pattern:
                    # Format HH:MM
                    start_hour = int(match.group(1))
                    start_min = int(match.group(2))
                    end_hour = int(match.group(3))
                    end_min = int(match.group(4))
                else:
                    # Format HH
                    start_hour = int(match.group(1))
                    start_min = 0
                    end_hour = int(match.group(2))
                    end_min = 0
                
                return {
                    'start_time': f"{start_hour:02d}:{start_min:02d}",
                    'end_time': f"{end_hour:02d}:{end_min:02d}"
                }
        
        return None
