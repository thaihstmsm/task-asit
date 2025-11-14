"""
LangGraph Service for orchestrating leave request workflow
"""
from typing import Dict, Any, List, Optional, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.tools import tool
from pydantic import BaseModel
import json

from .gemini_service import GeminiService
from .leave_request_service import LeaveRequest

class ConversationState(TypedDict):
    """State for conversation flow"""
    messages: List[Any]
    current_leave_request: Dict[str, Any]
    session_id: str
    extracted_info: Dict[str, Any]
    missing_fields: List[str]
    next_action: str
    confidence: float

class LeaveRequestWorkflow:
    """LangGraph workflow for processing leave requests"""
    
    def __init__(self, gemini_service: GeminiService):
        self.gemini_service = gemini_service
        self.graph = self._build_graph()
        self.memory = MemorySaver()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        
        # Create the graph
        workflow = StateGraph(ConversationState)
        
        # Add nodes
        workflow.add_node("extract_info", self._extract_information)
        workflow.add_node("validate_info", self._validate_information)
        workflow.add_node("ask_clarification", self._ask_clarification)
        workflow.add_node("confirm_request", self._confirm_request)
        
        # Define edges
        workflow.add_edge("extract_info", "validate_info")
        workflow.add_edge("validate_info", "ask_clarification")
        workflow.add_edge("validate_info", "confirm_request")
        workflow.add_edge("ask_clarification", "extract_info")
        workflow.add_edge("confirm_request", END)
        
        # Set entry point
        workflow.set_entry_point("extract_info")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "validate_info",
            self._should_ask_clarification,
            {
                "clarification_needed": "ask_clarification",
                "complete": "confirm_request"
            }
        )
        
        return workflow.compile(checkpointer=self.memory)
    
    def _extract_information(self, state: ConversationState) -> ConversationState:
        """Extract information from user message using Gemini"""
        # Get the latest user message
        latest_message = None
        for msg in reversed(state["messages"]):
            if isinstance(msg, HumanMessage):
                latest_message = msg.content
                break
        
        if not latest_message:
            return state
        
        # Extract information using Gemini
        extracted = self.gemini_service.extract_leave_request_info(
            latest_message, 
            state["current_leave_request"]
        )
        
        # Update state with extracted information
        if extracted.get("extracted_fields"):
            for field, value in extracted["extracted_fields"].items():
                if value is not None:
                    state["current_leave_request"][field] = value
        
        state["extracted_info"] = extracted
        state["confidence"] = extracted.get("confidence", 0.0)
        
        return state
    
    def _validate_information(self, state: ConversationState) -> ConversationState:
        """Validate extracted information and identify missing fields"""
        current_request = state["current_leave_request"]
        
        # Check required fields
        required_fields = ["employee_id", "leave_type_code", "start_date", "end_date"]
        missing = []
        
        for field in required_fields:
            if not current_request.get(field):
                missing.append(field)
        
        state["missing_fields"] = missing
        
        # Determine next action
        if missing:
            state["next_action"] = "clarification_needed"
        else:
            state["next_action"] = "complete"
        
        return state
    
    def _should_ask_clarification(self, state: ConversationState) -> str:
        """Determine if clarification is needed"""
        return state["next_action"]
    
    def _ask_clarification(self, state: ConversationState) -> ConversationState:
        """Ask for missing information"""
        missing_fields = state["missing_fields"]
        extracted_info = state["extracted_info"]
        
        # Generate clarification question using Gemini
        context = {
            "missing_fields": missing_fields,
            "current_state": state["current_leave_request"],
            "next_question": extracted_info.get("next_question", "")
        }
        
        clarification = self.gemini_service.generate_response(context)
        
        # Add AI message asking for clarification
        ai_message = AIMessage(content=clarification)
        state["messages"].append(ai_message)
        
        return state
    
    def _confirm_request(self, state: ConversationState) -> ConversationState:
        """Confirm the complete leave request"""
        current_request = state["current_leave_request"]
        
        # Generate confirmation message
        context = {
            "action": "confirm",
            "leave_request": current_request,
            "message": "Tất cả thông tin đã đầy đủ. Vui lòng xác nhận yêu cầu nghỉ phép."
        }
        
        confirmation = self.gemini_service.generate_response(context)
        
        # Add confirmation message
        ai_message = AIMessage(content=confirmation)
        state["messages"].append(ai_message)
        
        return state
    
    def process_message(self, message: str, session_id: str, current_state: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process a user message through the workflow"""
        
        # Initialize or get existing state
        if current_state is None:
            current_state = {
                "employee_id": None,
                "leave_type_code": None,
                "start_date": None,
                "end_date": None,
                "reason": None
            }
        
        # Create conversation state
        conv_state = ConversationState(
            messages=[HumanMessage(content=message)],
            current_leave_request=current_state,
            session_id=session_id,
            extracted_info={},
            missing_fields=[],
            next_action="",
            confidence=0.0
        )
        
        # Run the workflow
        try:
            result = self.graph.invoke(conv_state, config={"configurable": {"thread_id": session_id}})
            
            # Extract results
            return {
                "status": "success",
                "session_id": session_id,
                "current_state": result["current_leave_request"],
                "missing_fields": result["missing_fields"],
                "confidence": result["confidence"],
                "next_action": result["next_action"],
                "ai_response": result["messages"][-1].content if result["messages"] else ""
            }
            
        except Exception as e:
            print(f"Error in LangGraph workflow: {e}")
            return {
                "status": "error",
                "session_id": session_id,
                "error": str(e),
                "current_state": current_state
            }

class LangGraphService:
    """Main service for LangGraph operations"""
    
    def __init__(self, gemini_service: GeminiService):
        self.workflow = LeaveRequestWorkflow(gemini_service)
    
    def process_leave_request(self, message: str, session_id: str, current_state: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process leave request using LangGraph workflow"""
        return self.workflow.process_message(message, session_id, current_state)
    
    def get_session_state(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get current state for a session"""
        try:
            # This would typically query the memory store
            # For now, return None as we're using in-memory storage
            return None
        except Exception as e:
            print(f"Error getting session state: {e}")
            return None
