# Test đơn giản để kiểm tra logic hủy
import requests
import json

# Test API trực tiếp
def test_cancel_api():
    base_url = "http://localhost:8000"
    
    print("=== TESTING CANCEL API ===\n")
    
    # Test 1: Tạo session và thêm dữ liệu
    print("1. Tạo session và thêm dữ liệu:")
    response1 = requests.post(f"{base_url}/intake/leave", json={
        "message": "tôi muốn nghỉ ngày mai",
        "session_id": None
    })
    data1 = response1.json()
    print(f"Response: {json.dumps(data1, indent=2, ensure_ascii=False)}")
    session_id = data1.get('session_id')
    print()
    
    # Test 2: Thêm thêm dữ liệu
    print("2. Thêm thêm dữ liệu:")
    response2 = requests.post(f"{base_url}/intake/leave", json={
        "message": "lý do là ốm",
        "session_id": session_id
    })
    data2 = response2.json()
    print(f"Response: {json.dumps(data2, indent=2, ensure_ascii=False)}")
    print()
    
    # Test 3: Yêu cầu hủy
    print("3. Yêu cầu hủy:")
    response3 = requests.post(f"{base_url}/intake/leave", json={
        "message": "hủy",
        "session_id": session_id
    })
    data3 = response3.json()
    print(f"Response: {json.dumps(data3, indent=2, ensure_ascii=False)}")
    print()
    
    # Test 4: Xác nhận hủy
    print("4. Xác nhận hủy:")
    response4 = requests.post(f"{base_url}/intake/cancel", json={
        "session_id": session_id
    })
    data4 = response4.json()
    print(f"Response: {json.dumps(data4, indent=2, ensure_ascii=False)}")
    new_session_id = data4.get('session_id')
    print()
    
    # Test 5: Gửi tin nhắn mới với session_id mới
    print("5. Gửi tin nhắn mới với session_id mới:")
    response5 = requests.post(f"{base_url}/intake/leave", json={
        "message": "tôi muốn nghỉ ngày khác",
        "session_id": new_session_id
    })
    data5 = response5.json()
    print(f"Response: {json.dumps(data5, indent=2, ensure_ascii=False)}")
    print()
    
    print("=== TEST COMPLETED ===")

if __name__ == "__main__":
    try:
        test_cancel_api()
    except requests.exceptions.ConnectionError:
        print("❌ Không thể kết nối đến API. Vui lòng chạy backend trước.")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
