"""
Prompts for OpenAI API calls
These prompts are used to guide the AI's responses for different actions.
"""

# Prompt for analyzing code and providing ideas
IDEA_PROMPT = """Analyze the code in this screenshot and provide ideas on how to solve or improve it. 
Suggest approaches, identify potential issues, and recommend solutions. Be thorough and practical in your analysis."""

# Prompt for generating code solution
CODE_PROMPT = """Based on the code in this screenshot, provide a complete, well-documented solution with code. 
Include complexity analysis and explain the approach step by step. Provide working, production-ready code with proper error handling."""

# Prompt for walkthrough explanation
WALKTHROUGH_PROMPT = """Based on the code in this screenshot, provide a detailed step-by-step walkthrough explaining how to solve this problem. 
Break down each step clearly and explain the reasoning behind each decision. Make it easy to follow for someone learning the concept."""

# Prompt for generating tests
TESTS_PROMPT = """Generate thorough unit tests and edge-case tests for the last suggested interview problem, including inputs and expected outputs. 
Cover normal cases, edge cases, and error conditions. Provide clear test descriptions and expected results."""

# System prompts for different actions
IDEA_SYSTEM_PROMPT = "You are an expert code reviewer and software architect. Analyze code screenshots and provide insightful suggestions for improvement."

CODE_SYSTEM_PROMPT = "You are an expert software developer. Write clean, efficient, and well-documented code solutions."

WALKTHROUGH_SYSTEM_PROMPT = "You are an expert programming instructor. Explain solutions step-by-step in a clear and educational manner."

TESTS_SYSTEM_PROMPT = "You are an expert in software testing. Create comprehensive test cases that cover all scenarios."

