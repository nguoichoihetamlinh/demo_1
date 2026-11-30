import pandas as pd
import streamlit as st

from db import database as db
from services import master_data as M
from ui import require_role, show_error

st.set_page_config(page_title="Dữ liệu nền", layout="wide")
require_role("Quản trị hệ thống")
st.title("M1 Dữ liệu nền")

# Khai báo các trường bắt buộc (NOT NULL) cho từng bảng trong db.MASTER_TABLES
# Bạn chỉ cần điền thêm tên bảng và danh sách cột bắt buộc tương ứng vào đây
REQUIRED_COLUMNS = {
    "san_pham": ["ma_san_pham", "ten_san_pham", "don_vi_tinh", "trang_thai"],
    # Ví dụ cho các bảng khác (bỏ dấu # và sửa đúng tên cột trong DB của bạn):
    # "vat_tu": ["ma_vat_tu", "ten_vat_tu", "don_vi_tinh"],
    # "thiet_bi": ["ma_thiet_bi", "ten_thiet_bi", "trang_thai"],
    # "cong_doan": ["ma_cong_doan", "ten_cong_doan"],
    # "quy_trinh": ["ma_quy_trinh", "ma_san_pham", "ma_cong_doan"],
}

table = st.selectbox("Bảng dữ liệu", db.MASTER_TABLES)
df = db.list_rows(table)
st.dataframe(df, width="stretch", hide_index=True)

# Lấy danh sách cột bắt buộc của bảng đang chọn (nếu bảng chưa khai báo ở trên thì mặc định lấy cột khóa chính đầu tiên)
required_cols = REQUIRED_COLUMNS.get(table, [df.columns[0]] if len(df.columns) > 0 else [])

with st.expander("Thêm một dòng"):
    with st.form("them"):
        values = {
            c: st.text_input(f"{c} :red[*]" if c in required_cols else c)
            for c in df.columns
        }
        st.caption(":red[*] Trường thông tin bắt buộc nhập")
        if st.form_submit_button("Lưu"):
            data = {k: (v if v != "" else None) for k, v in values.items()}
            if show_error(db.insert_row, table, data) is not None:
                st.success("Đã thêm")
                st.rerun()

with st.expander("Xóa một dòng"):
    key_col = df.columns[0]
    key = st.selectbox(f"Chọn {key_col}", df[key_col].astype(str).tolist() if not df.empty else [])
    if st.button("Xóa") and key:
        show_error(db.delete_row, table, key_col, key)
        st.rerun()

with st.expander("Sửa một dòng"):
    if df.empty:
        st.info("Bảng hiện chưa có dữ liệu để sửa.")
    else:
        key_col = df.columns[0]
        key = st.selectbox(
            f"Chọn {key_col} cần sửa",
            df[key_col].astype(str).tolist(),
            key="edit_key_select",
        )
        old_row = df[df[key_col].astype(str) == key].iloc[0]

        with st.form(f"sua_{table}_{key}"):
            edit_values = {}
            for c in df.columns:
                raw_val = old_row[c]
                old_str = "" if pd.isna(raw_val) else str(raw_val)
                label = f"{c} :red[*]" if c in required_cols else c

                if c == key_col:
                    st.text_input(label, value=old_str, disabled=True)
                else:
                    edit_values[c] = st.text_input(label, value=old_str)
            st.caption(":red[*] Trường thông tin bắt buộc nhập")

            if st.form_submit_button("Lưu"):
                data = {k: (v if v != "" else None) for k, v in edit_values.items()}
                if show_error(db.update_row, table, key_col, key, data) is not None:
                    st.success("Đã cập nhật")
                    st.rerun()

st.subheader("Kiểm tra dữ liệu nền")
# TODO Buổi 2: viết M.validate_master_data và M.get_stock trong services/master_data.py
try:
    issues = M.validate_master_data()
except NotImplementedError:
    st.info("Chưa viết validate_master_data (Buổi 2)")
    st.stop()
if issues.empty:
    st.success("Không phát hiện vấn đề")
else:
    st.dataframe(issues, width="stretch", hide_index=True)

st.subheader("Tồn kho vật tư")
st.dataframe(M.get_stock(), width="stretch", hide_index=True)