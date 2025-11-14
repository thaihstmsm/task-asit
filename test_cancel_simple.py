# Test đơn giản để kiểm tra logic hủy
import uuid

# Simulate LeaveRequestOrchestrator behavior
class MockLeaveRequestOrchestrator:
    def __init__(self):
        self._sessions = {}
    
    def _ensure_session(self, session_id):
        if session_id and session_id in self._sessions:
            return session_id
        
        new_id = session_id or "sess-"
        counter = 1
        candidate = new_id
        while candidate in self._sessions:
            counter += 1
            candidate = f"{new_id}{counter}"
        
        self._sessions[candidate] = {"leave_days": [], "reason": None}
        return candidate
    
    def confirm_cancel(self, session_id):
        print(f"DEBUG: confirm_cancel called with session_id: {session_id}")
        print(f"DEBUG: Current sessions before delete: {list(self._sessions.keys())}")
        
        if session_id in self._sessions:
            old_session_data = self._sessions[session_id]
            print(f"DEBUG: Deleting session {session_id} with data: {old_session_data}")
            del self._sessions[session_id]
            print(f"DEBUG: Sessions after delete: {list(self._sessions.keys())}")
            
            new_session_id = str(uuid.uuid4())
            print(f"DEBUG: Generated new session_id: {new_session_id}")
            
            return {
                "status": "cancelled",
                "message": "Đã hủy yêu cầu hiện tại. Bạn có thể bắt đầu yêu cầu nghỉ phép mới.",
                "session_id": new_session_id,
                "current_state": None,
                "missing_fields": ["leave_days"],
                "confidence": 1.0
            }
        else:
            print(f"DEBUG: Session {session_id} not found")
            return {
                "status": "error",
                "message": "Session không tồn tại",
                "session_id": session_id
            }

def test_cancel_logic():
    print("=== TESTING CANCEL LOGIC ===\n")
    
    orchestrator = MockLeaveRequestOrchestrator()
    
    # Test 1: Tạo session và thêm dữ liệu
    print("1. Tạo session và thêm dữ liệu:")
    session_id = orchestrator._ensure_session("test-session-1")
    orchestrator._sessions[session_id]["leave_days"] = [{"date": "2024-01-01"}]
    orchestrator._sessions[session_id]["reason"] = "ốm"
    print(f"Session ID: {session_id}")
    print(f"Sessions: {list(orchestrator._sessions.keys())}")
    print(f"Session data: {orchestrator._sessions[session_id]}")
    print()
    
    # Test 2: Xác nhận hủy
    print("2. Xác nhận hủy:")
    result = orchestrator.confirm_cancel(session_id)
    print(f"Result: {result}")
    print(f"Sessions after cancel: {list(orchestrator._sessions.keys())}")
    print()
    
    # Test 3: Tạo session mới với session_id mới
    print("3. Tạo session mới với session_id mới:")
    new_session_id = result['session_id']
    new_session = orchestrator._ensure_session(new_session_id)
    print(f"New session ID: {new_session}")
    print(f"Sessions: {list(orchestrator._sessions.keys())}")
    print(f"New session data: {orchestrator._sessions[new_session]}")
    print()
    
    print("=== TEST COMPLETED ===")

if __name__ == "__main__":
    test_cancel_logic()
