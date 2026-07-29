import os
import struct
import logging
from dataclasses import dataclass
import json

LOG_FORMAT = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter(LOG_FORMAT))
logger.addHandler(handler)
# logger.handlers[0].setFormatter(logging.Formatter(LOG_FORMAT))


ASSET_DIR = os.path.join(os.path.dirname(__file__), "assets")
GLB_HEADER = struct.Struct("<4sII")
CHUNK_HEADER = struct.Struct("<I4s")

@dataclass
class GLB:
    magic: bytes
    version: int
    length: int
    metadata: dict
    def set_metadata(self, key: str, value: any):
        self.metadata[key] = value


def read_glb_file(file_path)-> GLB:

    with open(file_path, 'rb') as glb_file:
        # Read the GLB header
        header_data = glb_file.read(GLB_HEADER.size)
        if len(header_data) < GLB_HEADER.size:
            raise ValueError("Invalid GLB file: header is too short")
        magic, version, length = GLB_HEADER.unpack(header_data)
        logger.info(f"GLB Header - Magic: {magic}, Version: {version}, Length: {length}")
        if magic != b'glTF':
            raise ValueError("Invalid GLB file: incorrect magic number")
        if version != 2:
            raise ValueError("Unsupported GLB version: only version 2 is supported")
        if length == 0:
            raise ValueError("Invalid GLB file: length is zero")

        metadata = {}
        # Read chunks
        while glb_file.tell() < length:
            chunk_header_data = glb_file.read(CHUNK_HEADER.size)
            if not chunk_header_data:
                break
            chunk_length, chunk_type = CHUNK_HEADER.unpack(chunk_header_data)
            chunk_data = glb_file.read(chunk_length)
            logger.info(f"Chunk - Type: {chunk_type}, Length: {chunk_length}")
            metadata[chunk_type.decode('utf-8')] = chunk_data
            # Process chunk_data as needed
        return GLB(magic=magic, version=version, length=length, metadata=metadata)

def extract_textures(glb: GLB, output_dir: str):
    images_info = glb.metadata["JSON"]["images"]
    # buffers = glb.metadata["JSON"]["buffers"]
    buffer_views = glb.metadata["JSON"]["bufferViews"]

    for info in images_info:
        name = info["name"].split('.')[0]  # Remove file extension if present
        buffer_view_index = info["bufferView"]
        file_type = info["mimeType"].split('/')[-1]  # e.g., 'image/png' -> 'png'
        buffer_view = buffer_views[buffer_view_index]
        byte_offset = buffer_view["byteOffset"]
        byte_length = buffer_view["byteLength"]
        image_data = glb.metadata["BIN\x00"][byte_offset:byte_offset + byte_length]
        output_path = os.path.join(output_dir, f"{name}.{file_type}")
        with open(output_path, 'wb') as image_file:
            image_file.write(image_data)


if __name__ == "__main__":
    logger.info(f"Asset directory: {ASSET_DIR}")
    file_path = os.path.join(ASSET_DIR, "bus_sign.glb")
    glb = read_glb_file(file_path)
    glb_json = json.loads(glb.metadata['JSON'].decode('utf-8'))
    glb.set_metadata('JSON', glb_json)
    glb_json_str = json.dumps(glb_json, indent=4)
    # logger.info(f"GLB Metadata: {glb_json_str}")
    with open(os.path.join(ASSET_DIR, "bus_sign_metadata.json"), 'w') as json_file:
        json_file.write(glb_json_str)
    extract_textures(glb, ASSET_DIR)