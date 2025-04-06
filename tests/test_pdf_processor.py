import os
import pytest
from unittest.mock import Mock, patch
from tools.pdf_processor import PDFProcessor, process_pdf
import logging

# Configure test logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@pytest.fixture
def sample_pdf_text():
    """Sample PDF text for testing."""
    return """
    NAICS 111110 - Soybean Farming
    This industry comprises establishments primarily engaged in growing soybeans and/or producing soybean seeds.
    Cross-References: See also 111120, 111130

    NAICS 111120 - Oilseed (except Soybean) Farming
    This industry comprises establishments primarily engaged in growing oilseed crops (except soybeans).
    See also: 111110, 111130

    111130 - Dry Pea and Bean Farming
    This industry comprises establishments primarily engaged in growing dry peas and beans.
    """

@pytest.fixture
def mock_pdf_file(tmp_path, sample_pdf_text):
    """Create a mock PDF file for testing."""
    pdf_path = tmp_path / "test.pdf"
    with open(pdf_path, "w") as f:
        f.write(sample_pdf_text)
    return pdf_path

@pytest.fixture
def processor():
    """Create a PDFProcessor instance with mocked clients."""
    with patch('openai.OpenAI') as mock_openai, \
         patch('pinecone.Pinecone') as mock_pinecone:
        processor = PDFProcessor()
        processor.openai_client = Mock()
        processor.pinecone_client = Mock()
        processor.index = Mock()
        return processor

def test_extract_text_from_pdf(processor, mock_pdf_file):
    """Test text extraction from PDF."""
    with patch('pdfplumber.open') as mock_pdf:
        mock_page = Mock()
        mock_page.extract_text.return_value = "Sample text"
        mock_page.extract_tables.return_value = []
        mock_pdf.return_value.__enter__.return_value.pages = [mock_page]
        
        text = processor.extract_text_from_pdf(str(mock_pdf_file))
        assert text == "Sample text\n"
        mock_page.extract_text.assert_called_once()

def test_split_into_chunks(processor, sample_pdf_text):
    """Test splitting text into NAICS chunks."""
    chunks = processor.split_into_chunks(sample_pdf_text)
    
    assert len(chunks) == 3
    assert chunks[0]['naics_code'] == '111110'
    assert chunks[1]['naics_code'] == '111120'
    assert chunks[2]['naics_code'] == '111130'
    
    assert "Soybean Farming" in chunks[0]['description']
    assert "Oilseed" in chunks[1]['description']
    assert "Dry Pea and Bean" in chunks[2]['description']

def test_create_embeddings(processor):
    """Test creating embeddings and storing in Pinecone."""
    chunks = [
        {
            'naics_code': '111110',
            'description': 'Test description',
            'cross_references': 'Test cross-ref',
            'text': 'Test text'
        }
    ]
    
    mock_response = Mock()
    mock_response.data = [Mock(embedding=[0.1, 0.2, 0.3])]
    processor.openai_client.embeddings.create.return_value = mock_response
    
    processor.create_embeddings(chunks)
    
    processor.openai_client.embeddings.create.assert_called_once()
    processor.index.upsert.assert_called_once()

def test_process_pdf(processor, mock_pdf_file):
    """Test the complete PDF processing workflow."""
    with patch('tools.pdf_processor.PDFProcessor') as mock_processor_class:
        mock_processor = Mock()
        mock_processor_class.return_value = mock_processor
        
        mock_processor.extract_text_from_pdf.return_value = "Sample text"
        mock_processor.split_into_chunks.return_value = [{'naics_code': '111110'}]
        
        result = process_pdf(str(mock_pdf_file))
        
        assert result['filename'] == 'test.pdf'
        assert result['chunks_created'] == 1
        assert result['embeddings_created'] == 1
        assert not result['errors']

def test_error_handling(processor, mock_pdf_file):
    """Test error handling during PDF processing."""
    with patch('tools.pdf_processor.PDFProcessor') as mock_processor_class:
        mock_processor = Mock()
        mock_processor_class.return_value = mock_processor
        
        mock_processor.extract_text_from_pdf.side_effect = Exception("Test error")
        
        result = process_pdf(str(mock_pdf_file))
        
        assert result['filename'] == 'test.pdf'
        assert result['chunks_created'] == 0
        assert result['embeddings_created'] == 0
        assert len(result['errors']) == 1
        assert "Test error" in result['errors'][0]

def test_main_function(tmp_path, monkeypatch):
    """Test the main function with mocked directory and files."""
    # Create a temporary reference-docs directory
    ref_dir = tmp_path / "reference-docs"
    ref_dir.mkdir()
    
    # Create a test PDF file
    test_pdf = ref_dir / "test.pdf"
    test_pdf.write_text("Test content")
    
    # Mock the directory path
    monkeypatch.chdir(tmp_path)
    
    with patch('tools.pdf_processor.process_pdf') as mock_process_pdf:
        mock_process_pdf.return_value = {
            'filename': 'test.pdf',
            'chunks_created': 1,
            'embeddings_created': 1,
            'errors': []
        }
        
        from tools.pdf_processor import main
        main()
        
        mock_process_pdf.assert_called_once() 