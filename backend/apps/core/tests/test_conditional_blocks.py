# =============================================================================
# Form Builder - Conditional Blocks Tests
# Created: 2026-01-11
# Description: Tests for conditional block processing in notifications
# =============================================================================
"""
Tests for conditional block functionality in email notifications.

Tests cover:
- Basic conditional syntax
- All supported operators
- Nested conditions
- Edge cases and error handling
"""

import pytest
from apps.core.notifications import ConditionalBlockProcessor


class TestConditionalBlockProcessor:
    """Test suite for ConditionalBlockProcessor class."""
    
    def test_simple_is_operator_true(self):
        """Test basic 'is' operator when condition is true."""
        answers = {123: "admin"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]You are an admin[/if]'
        result = processor.process(content)
        
        assert result == "You are an admin"
    
    def test_simple_is_operator_false(self):
        """Test basic 'is' operator when condition is false."""
        answers = {123: "user"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]You are an admin[/if]'
        result = processor.process(content)
        
        assert result == ""
    
    def test_is_operator_case_insensitive(self):
        """Test that 'is' operator is case-insensitive."""
        answers = {123: "ADMIN"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]Match found[/if]'
        result = processor.process(content)
        
        assert result == "Match found"
    
    def test_isnot_operator(self):
        """Test 'isnot' operator."""
        answers = {123: "user"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 isnot "admin"]Not an admin[/if]'
        result = processor.process(content)
        
        assert result == "Not an admin"
    
    def test_contains_operator(self):
        """Test 'contains' operator."""
        answers = {123: "This is urgent"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 contains "urgent"]Urgent message[/if]'
        result = processor.process(content)
        
        assert result == "Urgent message"
    
    def test_not_contains_operator(self):
        """Test 'not_contains' operator."""
        answers = {123: "Normal message"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 not_contains "urgent"]Not urgent[/if]'
        result = processor.process(content)
        
        assert result == "Not urgent"
    
    def test_starts_with_operator(self):
        """Test 'starts_with' operator."""
        answers = {123: "Mr. John Smith"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 starts_with "Mr."]Formal greeting[/if]'
        result = processor.process(content)
        
        assert result == "Formal greeting"
    
    def test_ends_with_operator(self):
        """Test 'ends_with' operator."""
        answers = {123: "user@example.com"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 ends_with ".com"]Valid email[/if]'
        result = processor.process(content)
        
        assert result == "Valid email"
    
    def test_greater_than_operator(self):
        """Test 'greater_than' operator with numeric values."""
        answers = {123: "150"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 greater_than "100"]High value[/if]'
        result = processor.process(content)
        
        assert result == "High value"
    
    def test_less_than_operator(self):
        """Test 'less_than' operator with numeric values."""
        answers = {123: "50"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 less_than "100"]Low value[/if]'
        result = processor.process(content)
        
        assert result == "Low value"
    
    def test_is_empty_operator_with_empty_field(self):
        """Test 'is_empty' operator when field is empty."""
        answers = {123: ""}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is_empty]Field is empty[/if]'
        result = processor.process(content)
        
        assert result == "Field is empty"
    
    def test_is_empty_operator_with_value(self):
        """Test 'is_empty' operator when field has value."""
        answers = {123: "Some value"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is_empty]Field is empty[/if]'
        result = processor.process(content)
        
        assert result == ""
    
    def test_is_not_empty_operator(self):
        """Test 'is_not_empty' operator."""
        answers = {123: "Some value"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is_not_empty]Field has value[/if]'
        result = processor.process(content)
        
        assert result == "Field has value"
    
    def test_else_block_when_true(self):
        """Test [else] block when condition is true."""
        answers = {123: "admin"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]True content[else]False content[/if]'
        result = processor.process(content)
        
        assert result == "True content"
    
    def test_else_block_when_false(self):
        """Test [else] block when condition is false."""
        answers = {123: "user"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]True content[else]False content[/if]'
        result = processor.process(content)
        
        assert result == "False content"
    
    def test_nested_conditions(self):
        """Test nested conditional blocks."""
        answers = {123: "VIP", 456: "1000"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '''[if field:123 is "VIP"]
VIP Member
[if field:456 greater_than "500"]
High spender
[/if]
[/if]'''
        result = processor.process(content)
        
        assert "VIP Member" in result
        assert "High spender" in result
    
    def test_multiple_blocks(self):
        """Test multiple independent conditional blocks."""
        answers = {123: "admin", 456: "urgent"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '''[if field:123 is "admin"]Admin user[/if]
[if field:456 is "urgent"]Urgent request[/if]'''
        result = processor.process(content)
        
        assert "Admin user" in result
        assert "Urgent request" in result
    
    def test_list_value_handling(self):
        """Test handling of list values (checkboxes, multi-select)."""
        answers = {123: ["Option 1", "Option 2"]}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 contains "Option 1"]Found option[/if]'
        result = processor.process(content)
        
        assert result == "Found option"
    
    def test_missing_field(self):
        """Test behavior when field doesn't exist in answers."""
        answers = {999: "value"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"]Should not appear[/if]'
        result = processor.process(content)
        
        assert result == ""
    
    def test_invalid_syntax_ignored(self):
        """Test that invalid syntax is gracefully ignored."""
        answers = {123: "value"}
        processor = ConditionalBlockProcessor(answers)
        
        # Missing closing tag
        content = '[if field:123 is "value"]Content'
        result = processor.process(content)
        
        # Should return original content when invalid
        assert result == '[if field:123 is "value"]Content'
    
    def test_html_content_preserved(self):
        """Test that HTML within blocks is preserved."""
        answers = {123: "urgent"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "urgent"]<div class="alert"><strong>Urgent!</strong></div>[/if]'
        result = processor.process(content)
        
        assert '<div class="alert"><strong>Urgent!</strong></div>' in result
    
    def test_whitespace_handling(self):
        """Test that whitespace in values is handled correctly."""
        answers = {123: "  admin  "}
        processor = ConditionalBlockProcessor(answers)
        
        # is_empty should trim whitespace
        content = '[if field:123 is_not_empty]Has value[/if]'
        result = processor.process(content)
        
        assert result == "Has value"
    
    def test_numeric_comparison_with_non_numeric(self):
        """Test numeric operators with non-numeric values."""
        answers = {123: "not a number"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 greater_than "100"]Should not appear[/if]'
        result = processor.process(content)
        
        # Should fail gracefully and return empty
        assert result == ""
    
    def test_empty_content_block(self):
        """Test conditional block with empty content."""
        answers = {123: "admin"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "admin"][/if]'
        result = processor.process(content)
        
        assert result == ""
    
    def test_multiline_content(self):
        """Test conditional blocks with multiline content."""
        answers = {123: "VIP"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '''[if field:123 is "VIP"]
<h2>VIP Benefits</h2>
<ul>
    <li>Priority support</li>
    <li>Free shipping</li>
</ul>
[/if]'''
        result = processor.process(content)
        
        assert "<h2>VIP Benefits</h2>" in result
        assert "<li>Priority support</li>" in result
    
    def test_complex_nested_with_else(self):
        """Test complex nested conditions with else blocks."""
        answers = {123: "Premium", 456: "5000"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '''[if field:123 is "Premium"]
Premium Member
[if field:456 greater_than "1000"]
High value customer
[else]
Standard customer
[/if]
[else]
Regular Member
[/if]'''
        result = processor.process(content)
        
        assert "Premium Member" in result
        assert "High value customer" in result
        assert "Regular Member" not in result
    
    def test_special_characters_in_value(self):
        """Test handling of special characters in comparison values."""
        answers = {123: "user@example.com"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 is "user@example.com"]Email match[/if]'
        result = processor.process(content)
        
        assert result == "Email match"
    
    def test_zero_value_comparison(self):
        """Test comparison with zero values."""
        answers = {123: "0"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 greater_than "0"]Positive[else]Zero or negative[/if]'
        result = processor.process(content)
        
        assert result == "Zero or negative"
    
    def test_decimal_comparison(self):
        """Test comparison with decimal values."""
        answers = {123: "99.99"}
        processor = ConditionalBlockProcessor(answers)
        
        content = '[if field:123 less_than "100"]Under 100[/if]'
        result = processor.process(content)
        
        assert result == "Under 100"


class TestConditionalBlockIntegration:
    """Integration tests with MergeTagProcessor."""
    
    def test_conditional_blocks_with_merge_tags(self):
        """Test that conditional blocks work after merge tag processing."""
        from apps.core.notifications import MergeTagProcessor
        from apps.forms.models import Form
        from apps.responses.models import FormResponse
        from django.contrib.auth import get_user_model
        
        # This would require actual model instances
        # Placeholder for integration test
        pass


# Run tests with: pytest backend/apps/core/tests/test_conditional_blocks.py -v
