"""
Service Factory for managing dependencies and service initialization
"""
from typing import Optional
from .gemini_service import GeminiService, GeminiConfig
from .langgraph_service import LangGraphService
from .leave_request_service import LeaveRequestOrchestrator


class ServiceFactory:
    """Factory for creating and managing service instances"""
    
    _gemini_service: Optional[GeminiService] = None
    _langgraph_service: Optional[LangGraphService] = None
    _leave_request_service: Optional[LeaveRequestOrchestrator] = None
    
    @classmethod
    def get_gemini_service(cls) -> GeminiService:
        """Get or create Gemini service instance"""
        if cls._gemini_service is None:
            config = GeminiConfig(
                api_key=cls._get_env_var("GOOGLE_API_KEY"),
                model_name=cls._get_env_var("GEMINI_MODEL", "gemini-1.5-flash"),
                temperature=float(cls._get_env_var("GEMINI_TEMPERATURE", "0.1"))
            )
            cls._gemini_service = GeminiService(config)
        return cls._gemini_service
    
    @classmethod
    def get_langgraph_service(cls) -> LangGraphService:
        """Get or create LangGraph service instance"""
        if cls._langgraph_service is None:
            gemini_service = cls.get_gemini_service()
            cls._langgraph_service = LangGraphService(gemini_service)
        return cls._langgraph_service
    
    @classmethod
    def get_leave_request_service(cls) -> LeaveRequestOrchestrator:
        """Get or create Leave Request service instance"""
        if cls._leave_request_service is None:
            cls._leave_request_service = LeaveRequestOrchestrator()
        return cls._leave_request_service
    
    @classmethod
    def _get_env_var(cls, key: str, default: str = "") -> str:
        """Get environment variable with fallback"""
        import os
        return os.getenv(key, default)
    
    @classmethod
    def reset_services(cls):
        """Reset all service instances (useful for testing)"""
        cls._gemini_service = None
        cls._langgraph_service = None
        cls._leave_request_service = None
    
    @classmethod
    def initialize_services(cls):
        """Initialize all services (useful for startup)"""
        try:
            cls.get_gemini_service()
            cls.get_langgraph_service()
            cls.get_leave_request_service()
            return True
        except Exception as e:
            print(f"Error initializing services: {e}")
            return False
