import os
import zipfile
import xml.etree.ElementTree as ET
import logging
from typing import Optional

logger = logging.getLogger(__name__)

SUPPORTED_FORMATS = {".epub", ".pdf", ".mobi", ".txt"}


def get_file_format(filename: str) -> str:
    _, ext = os.path.splitext(filename)
    return ext.lstrip(".").lower()


def is_supported_format(filename: str) -> bool:
    _, ext = os.path.splitext(filename)
    return ext.lower() in SUPPORTED_FORMATS


def extract_epub_metadata(file_path: str) -> dict:
    metadata = {
        "title": "",
        "author": "",
        "description": "",
        "publisher": "",
        "language": "",
        "publish_date": "",
    }

    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            container_path = None
            if "META-INF/container.xml" in zf.namelist():
                container_xml = zf.read("META-INF/container.xml")
                root = ET.fromstring(container_xml)
                ns = {"c": "urn:oasis:names:tc:opendocument:xmlns:container"}
                rootfile = root.find(".//c:rootfile", ns)
                if rootfile is not None:
                    container_path = rootfile.get("full-path")

            if not container_path:
                for name in zf.namelist():
                    if name.endswith(".opf"):
                        container_path = name
                        break

            if container_path and container_path in zf.namelist():
                opf_content = zf.read(container_path)
                opf_root = ET.fromstring(opf_content)

                dc_ns = {"dc": "http://purl.org/dc/elements/1.1/"}

                title_elem = opf_root.find(".//dc:title", dc_ns)
                if title_elem is not None and title_elem.text:
                    metadata["title"] = title_elem.text.strip()

                author_elem = opf_root.find(".//dc:creator", dc_ns)
                if author_elem is not None and author_elem.text:
                    metadata["author"] = author_elem.text.strip()

                desc_elem = opf_root.find(".//dc:description", dc_ns)
                if desc_elem is not None and desc_elem.text:
                    metadata["description"] = desc_elem.text.strip()[:2000]

                pub_elem = opf_root.find(".//dc:publisher", dc_ns)
                if pub_elem is not None and pub_elem.text:
                    metadata["publisher"] = pub_elem.text.strip()

                lang_elem = opf_root.find(".//dc:language", dc_ns)
                if lang_elem is not None and lang_elem.text:
                    metadata["language"] = lang_elem.text.strip()

                date_elem = opf_root.find(".//dc:date", dc_ns)
                if date_elem is not None and date_elem.text:
                    metadata["publish_date"] = date_elem.text.strip()[:10]

    except Exception as e:
        logger.error(f"解析 EPUB 元数据失败: {e}")

    return metadata


def extract_metadata_from_file(file_path: str) -> dict:
    fmt = get_file_format(file_path)
    if fmt == "epub":
        return extract_epub_metadata(file_path)

    filename = os.path.basename(file_path)
    name_without_ext = os.path.splitext(filename)[0]
    metadata = {
        "title": name_without_ext.replace("_", " ").replace("-", " "),
        "author": "",
        "description": "",
        "publisher": "",
        "language": "",
        "publish_date": "",
    }

    if fmt == "txt":
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                first_lines = []
                for i, line in enumerate(f):
                    if i >= 20:
                        break
                    first_lines.append(line.strip())
                if first_lines:
                    metadata["description"] = " ".join(first_lines)[:500]
        except Exception:
            pass

    return metadata


def extract_cover_from_epub(file_path: str, output_dir: str) -> Optional[str]:
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            for name in zf.namelist():
                lower = name.lower()
                if "cover" in lower and any(
                    lower.endswith(ext) for ext in (".jpg", ".jpeg", ".png")
                ):
                    cover_data = zf.read(name)
                    ext = os.path.splitext(name)[1]
                    cover_filename = f"cover_{os.path.splitext(os.path.basename(file_path))[0]}{ext}"
                    cover_path = os.path.join(output_dir, cover_filename)
                    with open(cover_path, "wb") as f:
                        f.write(cover_data)
                    return cover_filename
    except Exception as e:
        logger.error(f"提取 EPUB 封面失败: {e}")
    return None