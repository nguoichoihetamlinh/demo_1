"""M1 Dữ liệu nền: kiểm tra tính hợp lệ và tồn kho."""
import pandas as pd

from db.database import query_df


def get_stock():
    """Tồn kho hiện tại của từng vật tư = tổng so_luong_con các lô; đánh dấu dưới mức tối thiểu."""
    df = query_df("""
        SELECT v.ma_vat_tu, v.ten_vat_tu, v.don_vi, v.ton_toi_thieu,
               COALESCE(SUM(l.so_luong_con), 0) AS ton_hien_tai
        FROM vat_tu v LEFT JOIN lo_vat_tu l ON l.ma_vat_tu = v.ma_vat_tu
        GROUP BY v.ma_vat_tu ORDER BY v.ma_vat_tu""")
    df["duoi_muc_toi_thieu"] = df["ton_hien_tai"] < df["ton_toi_thieu"]   # cột True/False
    return df


def validate_master_data():
    """Kiểm tra logic nghiệp vụ mà khóa ngoại không bắt được. Trả về DataFrame các vấn đề."""
    issues = []

    # 1. Kiểm tra tồn tối thiểu của vật tư không hợp lệ (< 0)
    bad_vt = query_df("SELECT ma_vat_tu, ten_vat_tu, ton_toi_thieu FROM vat_tu WHERE ton_toi_thieu < 0")
    for _, r in bad_vt.iterrows():
        issues.append({
            "bang": "vat_tu",
            "ma_ban_ghi": r["ma_vat_tu"],
            "van_de": f"Tồn tối thiểu âm ({r['ton_toi_thieu']})"
        })

    # 2. Kiểm tra lô vật tư có số lượng còn lại âm hoặc vượt quá số lượng nhập ban đầu
    bad_lo = query_df("""
        SELECT ma_lo, ma_vat_tu, so_luong_nhap, so_luong_con
        FROM lo_vat_tu
        WHERE so_luong_con < 0 OR so_luong_con > so_luong_nhap
    """)
    for _, r in bad_lo.iterrows():
        issues.append({
            "bang": "lo_vat_tu",
            "ma_ban_ghi": r["ma_lo"],
            "van_de": f"Số lượng còn ({r['so_luong_con']}) không hợp lệ so với nhập ({r['so_luong_nhap']})"
        })

    # 3. Kiểm tra sản phẩm đang dùng nhưng chưa khai báo quy trình công nghệ (routing)
    no_routing = query_df("""
        SELECT sp.ma_san_pham, sp.ten_san_pham
        FROM san_pham sp
        LEFT JOIN quy_trinh_cong_nghe qt ON qt.ma_san_pham = sp.ma_san_pham
        WHERE sp.trang_thai = 'đang dùng' AND qt.ma_san_pham IS NULL
    """)
    for _, r in no_routing.iterrows():
        issues.append({
            "bang": "san_pham",
            "ma_ban_ghi": r["ma_san_pham"],
            "van_de": f"Sản phẩm '{r['ten_san_pham']}' đang dùng nhưng chưa có quy trình công nghệ"
        })

    if not issues:
        return pd.DataFrame(columns=["bang", "ma_ban_ghi", "van_de"])

    return pd.DataFrame(issues)