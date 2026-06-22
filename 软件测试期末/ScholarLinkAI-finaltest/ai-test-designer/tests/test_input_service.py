from api.input_service import build_input_package, list_package_items_as_chunks


def test_manual_input_package_to_chunks():
    package = build_input_package(
        source_type="manual",
        content="R-LOGIN\n用户登录接口要求账号和密码必填",
        source_name="manual_input.txt",
        uploaded_by="tester",
    )
    assert package["source_type"] == "manual"
    assert package["items"]
    chunks = list_package_items_as_chunks(package)
    assert chunks
    assert "R-LOGIN" in chunks[0]["content"]


def test_csv_input_package():
    csv_text = "req_id,requirement\nR-SEARCH,搜索接口支持query参数\n"
    package = build_input_package(
        source_type="csv",
        content=csv_text,
        source_name="requirements.csv",
        uploaded_by="tester",
    )
    assert package["source_type"] == "csv"
    assert package["items"][0]["raw_format"] == "csv_row"
