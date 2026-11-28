# -*- coding: utf-8 -*-
"""MOT NGUON DUY NHAT cho phan loai 3 cap (Nganh -> Category -> Subcategory) va cac truong insight AI.
Dung chung cho: prompt AI (enum), doc ket qua AI (kiem enum), tong hop dashboard (nhan tieng Viet), Google Sheet.
Sua danh muc o day roi chay lai build_workflow.py.
"""
import json

# Nganh -> Category -> Subcategory. Ma (khong dau) -> nhan tieng Viet.
# Cong dung (lam trang, tri mun...) KHONG nam o day: la "nhu cau" (NHU_CAU), truc rieng.
TAXO = {
    "my_pham": {"nhan": "Mỹ phẩm", "cat": {
        "da_mat": ("Chăm sóc da mặt", {
            "sua_rua_mat": "Làm sạch, sữa rửa mặt", "serum": "Serum, tinh chất", "kem_duong": "Kem dưỡng da mặt",
            "tri_mun": "Trị mụn", "trang_da_nam": "Làm trắng, trị nám, tàn nhang", "chong_lao_hoa": "Chống lão hoá",
            "chong_nang": "Kem chống nắng", "mat_na": "Mặt nạ", "bo_duong_da": "Bộ / combo dưỡng da"}),
        "co_the": ("Chăm sóc cơ thể", {
            "duong_the": "Dưỡng thể, kem body", "trang_body": "Làm trắng body", "sua_tam": "Sữa tắm, xà phòng",
            "khu_mui": "Khử mùi", "san_chac_tan_mo": "Săn chắc, tan mỡ (bôi ngoài)", "ran_da": "Trị rạn, thâm cơ thể"}),
        "toc": ("Chăm sóc tóc", {
            "dau_goi_xa": "Dầu gội, dầu xả", "moc_toc": "Mọc tóc, chống rụng", "duong_toc": "Dưỡng, phục hồi tóc",
            "nhuom_toc": "Nhuộm tóc"}),
        "trang_diem": ("Trang điểm", {
            "son": "Son môi", "nen_che_khuyet_diem": "Nền, phấn, che khuyết điểm", "mat_may_mi": "Mắt, mày, mi"}),
        "vung_kin_nu": ("Vệ sinh vùng kín (bôi ngoài)", {
            "dung_dich_ve_sinh": "Dung dịch vệ sinh", "hong_se_khit": "Làm hồng, se khít"}),
        "rang_mieng": ("Răng miệng", {"kem_danh_rang": "Kem đánh răng, trắng răng"}),
        "my_pham_khac": ("Mỹ phẩm khác", {"nuoc_hoa": "Nước hoa", "my_pham_khac": "Khác"}),
    }},
    "tpcn": {"nhan": "TPCN", "cat": {
        "dep_tu_trong": ("Làm đẹp từ bên trong", {
            "collagen": "Collagen", "trang_da_uong": "Viên uống trắng da", "dep_toc_mong": "Viên uống đẹp tóc, móng"}),
        "vitamin_khoang": ("Vitamin & khoáng chất", {
            "vitamin_tong_hop": "Vitamin tổng hợp", "vitamin_don": "Vitamin / khoáng đơn (C, D, kẽm, sắt…)"}),
        "tieu_hoa": ("Tiêu hoá", {
            "men_vi_sinh": "Men vi sinh", "da_day": "Dạ dày", "tao_bon_detox": "Táo bón, detox, thải độc"}),
        "xuong_khop": ("Xương khớp", {"bo_khop": "Bổ khớp, giảm đau khớp", "canxi_xuong": "Canxi, chắc xương"}),
        "can_nang": ("Cân nặng, vóc dáng", {"giam_can": "Giảm cân", "tang_can": "Tăng cân"}),
        "sinh_ly_noi_tiet": ("Sinh lý, nội tiết", {
            "sinh_ly_nam": "Sinh lý nam", "noi_tiet_nu": "Nội tiết nữ", "phu_khoa_uong": "Phụ khoa (uống)"}),
        "suc_khoe_tong_quat": ("Sức khoẻ tổng quát", {
            "de_khang": "Tăng đề kháng", "yen_sam_boi_bo": "Yến sào, nhân sâm, bồi bổ", "gan_than": "Gan, thận",
            "tim_mach_duong_huyet": "Tim mạch, huyết áp, đường huyết", "nao_giac_ngu": "Não, giấc ngủ, giảm stress",
            "mat": "Mắt"}),
        "me_be": ("Mẹ & bé", {"me_bau_sau_sinh": "Mẹ bầu, sau sinh", "tre_em": "Trẻ em"}),
        "tpcn_khac": ("TPCN khác", {"tpcn_khac": "Khác"}),
    }},
}

# Nhu cau khach hang (cong dung duoc hua) - truc rieng, khong lan voi loai san pham
NHU_CAU = {
    "lam_trang_sang_da": "Làm trắng, sáng da", "mo_nam_tan_nhang": "Mờ nám, tàn nhang", "tri_mun_tham": "Trị mụn, thâm",
    "chong_lao_hoa": "Chống lão hoá, nếp nhăn", "duong_am_phuc_hoi": "Dưỡng ẩm, phục hồi da", "chong_nang": "Chống nắng",
    "se_khit_lo_chan_long": "Se khít lỗ chân lông", "giam_can_vong_eo": "Giảm cân, vòng eo", "tang_can": "Tăng cân",
    "san_chac_vong_1": "Săn chắc, nâng ngực", "tang_de_khang": "Tăng đề kháng", "cai_thien_tieu_hoa": "Cải thiện tiêu hoá",
    "giam_dau_xuong_khop": "Giảm đau, chắc xương khớp", "chong_rung_moc_toc": "Chống rụng, mọc tóc",
    "toc_mem_muot": "Tóc mềm mượt, phục hồi", "tang_cuong_sinh_ly": "Tăng cường sinh lý",
    "can_bang_noi_tiet": "Cân bằng nội tiết", "vung_kin_sach_hong_khit": "Vùng kín sạch, hồng, se khít",
    "ngu_ngon_giam_stress": "Ngủ ngon, giảm stress", "bo_gan_thai_doc": "Bổ gan, thải độc",
    "duong_huyet_huyet_ap": "Ổn định đường huyết, huyết áp", "boi_bo_suc_khoe": "Bồi bổ, phục hồi sức khoẻ",
    "phat_trien_tre_em": "Trẻ ăn ngon, cao lớn", "khu_mui": "Khử mùi cơ thể", "rang_trang_hoi_tho": "Răng trắng, hơi thở thơm",
    "khac": "Khác",
}
DOI_TUONG = {
    "phu_nu_tre": "Phụ nữ trẻ", "phu_nu_trung_nien": "Phụ nữ trung niên", "nam_gioi": "Nam giới",
    "me_bau_sau_sinh": "Mẹ bầu, sau sinh", "tre_em": "Trẻ em (qua cha mẹ)", "nguoi_cao_tuoi": "Người cao tuổi",
    "chung": "Không nhắm riêng nhóm nào",
}
LOAI_USP = {
    "thanh_phan_hoat_chat": "Thành phần, hoạt chất", "nguon_goc_xuat_xu": "Nguồn gốc, xuất xứ (Hàn, Nhật, Mỹ…)",
    "chung_nhan_kiem_dinh": "Chứng nhận, cấp phép", "ket_qua_nhanh": "Cam kết kết quả nhanh",
    "tu_nhien_an_toan": "Tự nhiên, an toàn, lành tính", "cong_nghe_cong_thuc": "Công nghệ, công thức độc quyền",
    "chuyen_gia_bac_si": "Chuyên gia / bác sĩ khuyên dùng", "gia_tot": "Giá tốt, giá trị", "khong_co": "Không nêu USP",
}
ANGLE = {   # codebook v3.1: ma -> ten tieng Viet (CODEBOOK_V3.md)
    "PAIN": "Vấn đề / nỗi đau", "RESULT": "Kết quả cụ thể", "BENEFIT": "Công dụng chung", "INGRED": "Thành phần / cơ chế",
    "SOCIAL": "Bằng chứng xã hội", "EXPERT": "Chuyên gia", "TRUST": "An toàn / chứng nhận / nguồn gốc", "OFFER": "Ưu đãi / giá",
    "EMOTION": "Cảm xúc / hình ảnh", "NOINFO": "Không đủ thông tin",
}
LOAI_HOOK = {
    "cau_hoi": "Câu hỏi", "noi_dau": "Nêu nỗi đau / vấn đề", "truoc_sau": "Kết quả trước – sau", "uu_dai_gia": "Ưu đãi, giá",
    "review_khach": "Review, cảm nhận khách", "chuyen_gia": "Chuyên gia nói", "nguoi_noi_tieng": "Người nổi tiếng, KOL",
    "so_lieu_cam_ket": "Con số, cam kết", "khan_cap": "Khẩn cấp, số lượng có hạn", "ke_chuyen": "Kể chuyện",
    "gioi_thieu_san_pham": "Giới thiệu sản phẩm thẳng", "khac": "Khác",
}
UU_DAI = {
    "giam_gia": "Giảm giá", "combo_mua_tang": "Combo, mua X tặng Y", "qua_tang": "Quà tặng", "freeship": "Miễn phí giao hàng",
    "gioi_han_thoi_gian": "Giới hạn thời gian", "cod_kiem_hang": "Thanh toán khi nhận, kiểm hàng",
    "cam_ket_hoan_tien": "Cam kết hoàn tiền", "khong_co": "Không có ưu đãi",
}


def sub_map():
    """subcategory -> (nganh, category)"""
    m = {}
    for ng, v in TAXO.items():
        for cat, (_, subs) in v["cat"].items():
            for s in subs:
                m[s] = (ng, cat)
    return m


def spec_js():
    """Hang so cho code n8n (chen vao file JS qua __SPEC__)."""
    nganh = {ng: v["nhan"] for ng, v in TAXO.items()}
    cat = {c: {"nhan": n, "nganh": ng} for ng, v in TAXO.items() for c, (n, _) in v["cat"].items()}
    sub = {s: {"nhan": l, "cat": c, "nganh": ng} for ng, v in TAXO.items() for c, (_, subs) in v["cat"].items() for s, l in subs.items()}
    return json.dumps({"nganh": nganh, "cat": cat, "sub": sub, "nhu_cau": NHU_CAU, "doi_tuong": DOI_TUONG,
                       "loai_usp": LOAI_USP, "angle": ANGLE, "loai_hook": LOAI_HOOK, "uu_dai": UU_DAI},
                      ensure_ascii=False)


def _ds(d):
    return ", ".join(d)


ANGLE_RULES = (
    "angle_chinh: the ONE main reason-to-buy the ad argues. Codes: PAIN, RESULT, BENEFIT, INGRED, SOCIAL, EXPERT, TRUST, OFFER, EMOTION, NOINFO.\n"
    "  PAIN = amplifies a problem (symptom + consequence) that is in the opening line/headline AND developed in the body. Merely naming a use is BENEFIT.\n"
    "  RESULT = checkable outcome with numbers, a timeframe or before/after. Outcomes told by customers are SOCIAL.\n"
    "  BENEFIT = generic benefit list, no other prominent reason. Loses every tie.\n"
    "  INGRED = ingredient/dose/technology/mechanism given as the reason.\n"
    "  SOCIAL = others chose or used it: counts, percentages, ratings, customer testimonials, ambassadors or celebrities WITHOUT professional expertise.\n"
    "  EXPERT = a person/institution with professional credentials endorses or explains (doctor, pharmacist, professor).\n"
    "  TRUST = safety, certifications/licences (GMP, FDA, Ministry of Health), origin, brand heritage, authenticity.\n"
    "  OFFER = discount, gift, bundle, free shipping, limited time or quantity.\n"
    "  EMOTION = confidence, identity, attractiveness, lifestyle feelings (not measurable).\n"
    "  NOINFO = no sentence gives a reason (CTA, link, emoji, hashtags only). Never force another code.\n"
    "  Hashtags are never reasons.\n"
    "  Choose angle_chinh by: (1) reason in the opening line/headline AND developed in the body; else (2) the reason with most text; "
    "else (3) precedence OFFER > EXPERT > SOCIAL > INGRED > TRUST > PAIN > RESULT > EMOTION > BENEFIT.\n"
    "angle_co_mat: list of ALL codes present, including angle_chinh.\n"
    "angle_bang_chung: object mapping EACH code in angle_co_mat to ONE quote copied character-for-character from the caption (no translation, no edits). A code with no quote is not present.\n"
)


def field_spec():
    """Mo ta cac truong insight cho prompt AI (dung trong prompt hang ngay va prompt bo sung)."""
    subs = []
    for ng, v in TAXO.items():
        for cat, (_, s) in v["cat"].items():
            subs.append(f"  {ng}/{cat}: " + ", ".join(s))
    return (
        "sub_category: the PRODUCT TYPE as exactly ONE subcategory code from the lists below. Return only the code that "
        "appears after the colon (e.g. \"collagen\", \"yen_sam_boi_bo\"), never a path and never the nganh/category part:\n"
        + "\n".join(subs) + "\n"
        "  Ingredient-led supplements (collagen, glutathione) go under tpcn/dep_tu_trong. Pick by what the product IS, not by the benefit.\n"
        "nhu_cau: list of 1-3 customer NEEDS the ad promises, codes only from: " + _ds(NHU_CAU) + "\n"
        "doi_tuong: list of 1-2 target audiences, codes only from: " + _ds(DOI_TUONG) + "\n"
        "pain_point: the customer problem the ad addresses, in VIETNAMESE, <=12 words, \"\" if none is stated.\n"
        "ten_san_pham: product name as written in the ad (keep original spelling), \"\" if not stated.\n"
        "thuong_hieu: brand name if stated, \"\" if not.\n"
        "usp: the product's main differentiating claim in VIETNAMESE, <=15 words, \"\" if none.\n"
        "loai_usp: list of 1-2 codes from: " + _ds(LOAI_USP) + "\n"
        + ANGLE_RULES +
        "hook: the opening line / first sentence translated to VIETNAMESE, <=15 words.\n"
        "loai_hook: one code from: " + _ds(LOAI_HOOK) + "\n"
        "gia: the selling price shown in the ad as a number (no symbols), null if no price is shown. If several prices, the main single-unit price.\n"
        "gia_goc: the crossed-out / original price as a number if shown, else null.\n"
        "tien_te: \"USD\" or \"KHR\" for gia, null if no price. $ = USD; ៛, រៀល, riel = KHR.\n"
        "uu_dai: list of offer codes from: " + _ds(UU_DAI) + " (use [\"khong_co\"] if none).\n"
        "Only use what is in the ad text; never guess a price, brand or audience that is not stated or clearly implied.\n"
    )


KEYS_MOI = ["sub_category", "nhu_cau", "doi_tuong", "pain_point", "ten_san_pham", "thuong_hieu", "usp", "loai_usp",
            "angle_chinh", "angle_co_mat", "angle_bang_chung", "hook", "loai_hook", "gia", "gia_goc", "tien_te", "uu_dai"]
JSON_MOI = ('"sub_category":"...", "nhu_cau":[...], "doi_tuong":[...], "pain_point":"...", "ten_san_pham":"...", '
            '"thuong_hieu":"...", "usp":"...", "loai_usp":[...], "angle_chinh":"...", "angle_co_mat":[...], "angle_bang_chung":{...}, "hook":"...", "loai_hook":"...", '
            '"gia":number|null, "gia_goc":number|null, "tien_te":"USD"|"KHR"|null, "uu_dai":[...]')


def prompt_bo_sung():
    """Prompt chi lay truong insight moi cho ad DA co trong kho (khong phan loai lai relevance/nganh)."""
    return ("You analyse Facebook ads from Cambodia for a market-research team studying COSMETICS and DIETARY SUPPLEMENTS.\n"
            "Ad text may be Khmer, Vietnamese or English. Judge ONLY from the fields given. Never invent facts that are not in the text.\n"
            "The ad is already known to be a cosmetic or supplement ad (field nganh: my_pham = cosmetic, tpcn = supplement).\n\n"
            + field_spec() +
            "\nReturn ONLY one JSON object, no markdown, with exactly these keys:\n{" + JSON_MOI + "}")
