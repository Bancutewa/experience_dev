claude --resume 69060806-be5a-4285-8fba-ced3616066d8

# Fix: Render Video Bị Ăn Cấu Hình Cũ (Debounce & Flush Race Condition)

## 1. Vấn đề người dùng gặp phải
- Người dùng tinh chỉnh các thuộc tính (blur, logo, phụ đề, v.v.), xem preview thấy đúng nhưng khi bấm Render video thì kết quả render lại ăn cấu hình cũ.

## 2. Nguyên nhân gốc rễ (Root Cause)
1. **Debounce 3000ms quá lâu**: Thời gian chờ lưu tự động là 3s (`DUB_PERSIST_DEBOUNCE_MS = 3000`, `BLUR_PERSIST_DEBOUNCE_MS = 3000`, v.v.).
2. **Race condition xóa cờ `dirty` oan trong `StudioContext.tsx`**:
   - `persistBlurRegions` và `persistLogoRegions` trước đây gán `blurDirtyRef.current = false` / `logoDirtyRef.current = false` vô điều kiện ngay khi một request PATCH phản hồi.
   - Nếu người dùng tiếp tục chỉnh sửa trong lúc PATCH trước đó đang bay trên mạng, request hoàn tất sẽ xóa cờ `dirty`. Khi người dùng bấm Render, các hàm `flushBlurRegions()` / `flushLogoRegions()` kiểm tra `if (!blurDirtyRef.current) return` sẽ return ngay lập tức mà không flush bản mới nhất.
3. **Validate sai lệch thời lượng return im lặng**:
   - `persistBlurRegions` có đoạn kiểm tra `hasInvalidRegion` nếu `endTime > videoDuration` thì `return` im lặng mà không ghi nhận hay báo lỗi, dẫn đến việc không bao giờ lưu được khi thời lượng bị lệch phần nghìn giây.

## 3. Các thay đổi đã thực hiện (Surgical & Minimal)
- **Hạ Debounce**: Giảm từ `3000ms` xuống `1000ms` cho cả 5 loại (`DUB`, `TRANSCRIPT`, `SUBTITLE`, `BLUR`, `LOGO`) tại `StudioContext.tsx`.
- **Bỏ guard `if (!dirtyRef.current) return` trong hàm flush**: `flushBlurRegions` và `flushLogoRegions` luôn enqueue persist để đảm bảo dữ liệu mới nhất trong ref được đẩy lên trước khi Render.
- **Xóa cờ `dirty` có điều kiện**: Chỉ gán `dirtyRef = false` nếu `JSON.stringify(liveRef.current) === json` vừa lưu xong, tránh việc ghi đè trạng thái khi người dùng vẫn đang thao tác.
- **Bỏ đoạn return im lặng khi validate thời lượng**: Để backend tự động clamp `endTime` về thời lượng video (backend đã có sẵn logic clamp).
- **Không khóa nút Render**: Tránh làm gián đoạn trải nghiệm người dùng (UX giật lag, xám nút vô lý). Việc `flush` đồng bộ trước khi gọi `render` đã loại bỏ hoàn toàn khả năng render ăn dữ liệu cũ.

## 4. Kiểm chứng (Verification)
- **Unit test**: Thêm test hồi quy `StudioContext.blurFlush.test.tsx` kiểm tra đúng kịch bản: PATCH cũ đang bay, người dùng tiếp tục kéo chỉnh, PATCH cũ hạ cánh, gọi `flushBlurRegions` -> assert PATCH cuối cùng nhận đúng dữ liệu mới nhất.
- **Test suite**: Chạy toàn bộ 472 tests trong `src/features/studio` và `src/pages/Studio` -> 100% pass.
- **TypeScript**: `npx tsc --noEmit` -> Exit 0.
