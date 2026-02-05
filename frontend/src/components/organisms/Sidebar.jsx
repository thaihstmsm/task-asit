import React from 'react'
import { CheckCircle, Calendar, Clock, AlertCircle, BarChart3 } from 'lucide-react'
import { Button } from '../atoms/Button'
import { ProgressBar } from '../atoms/ProgressBar'
import { UI_STATE, API_STATUS } from '../../constants'

export function Sidebar({
    currentRequest,
    currentProgress,
    leaveTypes,
    sessionId,
    uiState,
    isLoading,
    isActionCompleted,
    onConfirmRequest
}) {
    return (
        <div className="w-80 bg-white border-l border-gray-200 p-4 space-y-6">
            {/* Current Request */}
            {currentRequest && uiState === UI_STATE.READY && (
                <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-3">
                        <CheckCircle className="w-5 h-5 text-green-600" />
                        <h3 className="font-semibold text-green-800">Yêu cầu sẵn sàng</h3>
                    </div>
                    <div className="space-y-2 text-sm">
                        {currentRequest.data.leave_days && currentRequest.data.leave_days.map((day, index) => (
                            <div key={index} className="border-l-2 border-green-300 pl-3">
                                <div className="flex items-center space-x-2">
                                    <Calendar className="w-4 h-4 text-gray-500" />
                                    <span>Ngày {index + 1}: {day.start_date} → {day.end_date}</span>
                                </div>
                                <div className="flex items-center space-x-2">
                                    <Clock className="w-4 h-4 text-gray-500" />
                                    <span>Loại: {day.leave_type_code}</span>
                                </div>
                            </div>
                        ))}
                        {currentRequest.data.reason && (
                            <div className="flex items-start space-x-2">
                                <AlertCircle className="w-4 h-4 text-gray-500 mt-0.5" />
                                <span className="text-xs">Lý do: {currentRequest.data.reason}</span>
                            </div>
                        )}
                    </div>
                    <Button
                        onClick={onConfirmRequest}
                        disabled={isLoading || isActionCompleted}
                        variant="success"
                        className="w-full mt-3 text-sm"
                    >
                        {isLoading ? 'Đang gửi...' : 'Xác nhận tạo đơn'}
                    </Button>
                </div>
            )}

            {/* Current Progress */}
            {currentProgress && uiState === UI_STATE.COLLECTING && (
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                    <div className="flex items-center space-x-2 mb-3">
                        <BarChart3 className="w-5 h-5 text-blue-600" />
                        <h3 className="font-semibold text-blue-800">Đang thu thập thông tin</h3>
                    </div>
                    <ProgressBar
                        percentage={currentProgress.completion_percentage}
                        label="Tiến độ"
                    />
                    <div className="text-xs text-blue-600 mt-2">
                        {currentProgress.completed_fields}/{currentProgress.total_fields} trường đã hoàn thành
                    </div>
                </div>
            )}

            {/* Leave Types */}
            <div>
                <h3 className="font-semibold text-gray-900 mb-3 flex items-center space-x-2">
                    <Calendar className="w-5 h-5" />
                    <span>Loại nghỉ có sẵn</span>
                </h3>
                <div className="space-y-2">
                    {leaveTypes.map(lt => (
                        <div key={lt.code} className="flex items-center justify-between p-2 bg-gray-50 rounded-lg">
                            <span className="font-medium text-gray-900">{lt.code}</span>
                            <span className="text-sm text-gray-600">{lt.name}</span>
                        </div>
                    ))}
                </div>
            </div>

            {/* Session Info */}
            {sessionId && (
                <div className="text-xs text-gray-500 border-t pt-4">
                    <p className="text-gray-600 mb-1">Session ID:</p>
                    <p className="break-all font-mono text-gray-500">{sessionId}</p>
                </div>
            )}
        </div>
    )
}
