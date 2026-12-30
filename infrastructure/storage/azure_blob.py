from azure.storage.blob import BlobServiceClient, ContentSettings


class AzureBlobStorageAdapter:
    def __init__(self, connection_string: str, container_name: str) -> None:
        self.container_name = container_name
        self.client = BlobServiceClient.from_connection_string(connection_string)
        self.container_client = self.client.get_container_client(container_name)

    def upload_bytes(self, blob_path: str, content: bytes, content_type: str) -> str:
        blob_client = self.container_client.get_blob_client(blob_path)
        blob_client.upload_blob(
            content,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
        return blob_client.url