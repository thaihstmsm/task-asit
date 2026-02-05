import React from 'react'
import { Button } from '../atoms/Button'
import { ProgressBar } from '../atoms/ProgressBar'
import { API_STATUS, DEFAULT_MESSAGES } from '../../constants'

export function MessageActions({
    message,
    isLoading,
    isActionCompleted,
    onConfirmCancel,
    onContinue,
    onConfirmRequest,
    onRejectRequest
}) {
    const { data = {} } = message

    // Cancel Confirmation Actions
    if (data.status === API_STATUS.PENDING_CANCEL) {
        return (
            <div className="mt-3 flex space-x-2">
                <Button
                    onClick={onConfirmCancel}
                    disabled={isLoading}
                    variant="danger"
                    className="text-sm px-3 py-1"
                >
                    {isLoading ? 'Đang hủy...' : 'Xác nhận hủy'}
                </Button>
                <Button
                    onClick={onContinue}
                    disabled={isLoading}
                    variant="secondary"
                    className="text-sm px-3 py-1"
                >
                    Tiếp tục
                </Button>
            </div>
        )
    }

    // Confirm Request Actions
    if (data.status === API_STATUS.READY) {
        return (
            <div className="mt-3 flex space-x-2">
                <Button
                    onClick={onConfirmRequest}
                    disabled={isLoading || isActionCompleted}
                    variant="success"
                    className="text-sm"
                >
                    {isLoading ? 'Đang xử lý...' : isActionCompleted ? 'Đã xác nhận' : 'Xác nhận'}
                </Button>
                <Button
                    onClick={onRejectRequest}
                    disabled={isLoading || isActionCompleted}
                    variant="danger"
                    className="text-sm"
                >
                    {isActionCompleted ? 'Đã hủy' : 'Hủy'}
                </Button>
            </div>
        )
    }

    // Progress Bar
    if (message.showProgress && data.progress) {
        return (
            <div className="mt-3">
                <ProgressBar
                    percentage={data.progress.completion_percentage}
                    label="Tiến độ thu thập thông tin"
                />
                <div className="text-xs text-gray-500 mt-1">
                    {data.progress.completed_fields}/{data.progress.total_fields} trường đã hoàn thành
                </div>
            </div>
        )
    }

    return null
}
