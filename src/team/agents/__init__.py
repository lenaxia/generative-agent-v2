"""
Code Development Team Agents Package

This package contains the modules for the specialized agents in the code development team.
"""

from team.agents.product_manager import create_product_manager
from team.agents.system_designer import create_system_designer
from team.agents.developer import create_developer
from team.agents.quality_assurance import create_quality_assurance

# Keep old imports for reference but comment them out
# from team.agents.architect import create_architect
# from team.agents.designer import create_designer
# from team.agents.coder import create_coder
# from team.agents.test_writer import create_test_writer
# from team.agents.reviewer import create_reviewer
# from team.agents.approver import create_approver

__all__ = [
    'create_product_manager',
    'create_system_designer',
    'create_developer',
    'create_quality_assurance'
]
