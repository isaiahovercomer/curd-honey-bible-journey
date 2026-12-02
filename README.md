# curd-honey-bible-journey

## 搜尋索引

執行 `python3 tools/ocr/build_index.py` 重建 `search-index.json`。圖卡目錄是課程與頁數的依據；Git 紀錄 `bc0a3d0:search-index.json` 保存原有完整索引（並非完整原始 OCR 紀錄；建置時須有此 Git 物件），`tools/ocr/data/` 的逐課 OCR 紀錄優先覆蓋基礎索引。新增或更正圖卡時，請在該目錄加入或更新對應的逐頁 JSON，鍵為 `冊序-課號/頁碼`（頁碼兩位數）。腳本會檢查課程、頁碼、空白及多餘來源，全部通過才寫出索引。原始 OCR 保留原文，建置輸出及網站顯示時才統一用字。舊課程未保留在 `data/` 的原始 OCR，僅能使用基礎索引；如需逐字核對，須對照圖卡。

瀏覽器回歸測試：安裝 Python Playwright 及 Chrome 後執行 `python3 -m unittest discover -s tests -v`。
