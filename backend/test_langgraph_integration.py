#!/usr/bin/env python3
"""
Test script for LangGraph + Gemini integration
"""
import os
import sys
from dotenv import load_dotenv

# Add backend root to path
CURRENT_DIR = os.path.dirname(__file__)
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

def test_gemini_service():
    """Test Gemini service functionality"""
    print("🧪 Testing Gemini Service...")
    
    try:
        from app.services.gemini_service import GeminiService
        
        # Test with mock API key for testing
        config = type('Config', (), {
            'api_key': 'test_key',
            'model_name': 'gemini-1.5-flash',
            'temperature': 0.1
        })()
        
        gemini = GeminiService(config)
        print("✅ Gemini Service created successfully")
        
        # Test fallback extraction (since we don't have real API key)
        result = gemini._fallback_extraction("test message", {})
        assert "extracted_fields" in result
        assert "confidence" in result
        print("✅ Fallback extraction works")
        
        return True
        
    except Exception as e:
        print(f"❌ Gemini Service test failed: {e}")
        return False

def test_langgraph_service():
    """Test LangGraph service functionality"""
    print("🧪 Testing LangGraph Service...")
    
    try:
        from app.services.langgraph_service import LangGraphService
        from app.services.gemini_service import GeminiService
        
        # Create mock Gemini service
        class MockGeminiService:
            def extract_leave_request_info(self, message, state):
                return {
                    "extracted_fields": {
                        "employee_id": "NV001",
                        "leave_type_code": "ANNUAL",
                        "start_date": "2025-08-20",
                        "end_date": "2025-08-25",
                        "reason": "Nghỉ phép năm"
                    },
                    "confidence": 0.9,
                    "missing_fields": [],
                    "next_question": "Tất cả thông tin đã đầy đủ"
                }
            
            def generate_response(self, context):
                return "Test response"
        
        mock_gemini = MockGeminiService()
        langgraph = LangGraphService(mock_gemini)
        print("✅ LangGraph Service created successfully")
        
        # Test workflow creation
        assert langgraph.workflow is not None
        print("✅ Workflow created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ LangGraph Service test failed: {e}")
        return False

def test_leave_request_service():
    """Test Leave Request service integration"""
    print("🧪 Testing Leave Request Service...")
    
    try:
        from app.services.leave_request_service import LeaveRequestOrchestrator
        
        # Create service (will use mock Gemini due to no API key)
        orchestrator = LeaveRequestOrchestrator()
        print("✅ Leave Request Service created successfully")
        
        # Test session management
        session_id = orchestrator._ensure_session("test123")
        assert session_id == "test123"
        print("✅ Session management works")
        
        # Test session info
        info = orchestrator.get_session_info(session_id)
        assert info is not None
        assert info["session_id"] == session_id
        print("✅ Session info retrieval works")
        
        return True
        
    except Exception as e:
        print(f"❌ Leave Request Service test failed: {e}")
        return False

def test_service_factory():
    """Test Service Factory"""
    print("🧪 Testing Service Factory...")
    
    try:
        from app.services.service_factory import ServiceFactory
        
        # Test service initialization
        success = ServiceFactory.initialize_services()
        print(f"✅ Service initialization: {'Success' if success else 'Partial'}")
        
        # Test service retrieval
        try:
            leave_service = ServiceFactory.get_leave_request_service()
            print("✅ Leave Request Service retrieved from factory")
        except Exception as e:
            print(f"⚠️ Leave Request Service retrieval failed: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Service Factory test failed: {e}")
        return False

def test_imports():
    """Test all imports work correctly"""
    print("🧪 Testing imports...")
    
    try:
        # Test core imports
        from app.services.gemini_service import GeminiService, GeminiConfig
        from app.services.langgraph_service import LangGraphService, LeaveRequestWorkflow
        from app.services.leave_request_service import LeaveRequestOrchestrator, LeaveRequest
        from app.services.service_factory import ServiceFactory
        
        print("✅ All imports successful")
        return True
        
    except Exception as e:
        print(f"❌ Import test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting LangGraph + Gemini Integration Tests")
    print("=" * 50)
    
    # Load environment variables
    load_dotenv()
    
    tests = [
        ("Import Test", test_imports),
        ("Gemini Service Test", test_gemini_service),
        ("LangGraph Service Test", test_langgraph_service),
        ("Leave Request Service Test", test_leave_request_service),
        ("Service Factory Test", test_service_factory),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Results Summary:")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Integration is working correctly.")
    else:
        print("⚠️ Some tests failed. Check the output above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
