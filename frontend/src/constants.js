// API Status Codes
export const API_STATUS = {
    NEED_MORE_INFO: 'need_more_info',
    READY: 'ready',
    ERROR: 'error',
    CANCELLED: 'cancelled',
    PENDING_CANCEL: 'pending_cancel',
    AUTO_CONFIRM: 'auto_confirm'
}

// UI States
export const UI_STATE = {
    IDLE: 'idle',
    LOADING: 'loading',
    COLLECTING: 'collecting',
    READY: 'ready',
    CANCELLED: 'cancelled',
    PENDING_CANCEL: 'pending_cancel',
    ERROR: 'error'
}

// Action Types
export const ACTION_TYPES = {
    CONFIRM: 'confirm',
    SEND_MESSAGE: 'send_message'
}

// Message Types
export const MESSAGE_TYPES = {
    USER: 'user',
    ASSISTANT: 'assistant',
    SYSTEM: 'system'
}

// Cancel Keywords (for reference)
export const CANCEL_KEYWORDS = [
    'hủy', 'huy', 'cancel', 'dừng', 'dung', 'thôi', 'thoi',
    'làm lại', 'lam lai', 'reset', 'xóa', 'xoa', 'delete', 'clear'
]

// API Endpoints
export const API_ENDPOINTS = {
    INTAKE_LEAVE: '/intake/leave',
    CONFIRM_LEAVE: '/confirm/leave',
    LEAVE_TYPES: '/reference/leave-types',
    HEALTH: '/health'
}

// Default Messages
export const DEFAULT_MESSAGES = {
    WELCOME: 'Xin chào! Tôi là trợ lý AI giúp bạn tạo yêu cầu nghỉ phép. Hãy cho tôi biết thông tin của bạn.',
    CANCELLED: '🔄 Đã hủy yêu cầu hiện tại. Bạn có thể bắt đầu yêu cầu nghỉ phép mới.',
    CONFIRM_CANCEL: '⚠️ Bạn có chắc chắn muốn hủy yêu cầu hiện tại không?',
    ERROR: 'Có lỗi xảy ra, vui lòng thử lại.',
    CONNECTION_ERROR: 'Có lỗi kết nối, vui lòng thử lại.',
    CONFIRM_REQUEST: 'Bạn có muốn xác nhận tạo đơn nghỉ phép không?'
}
