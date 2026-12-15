import pytest
from mcp_server.config import MCPSettings
from app.services.link_attribution import sanitize_agent_label


@pytest.mark.parametrize('value',[None,' Agent 1._:/- ','a'*40,'a'*41,'a'*10000,'x\x00','\tx','x\n','x\u202e','x\u200b','e\u0301','☃','<script>','', '   '])
def test_agent_label_validation_matches_backend(value):
    assert MCPSettings(MCP_AGENT_LABEL=value).MCP_AGENT_LABEL==sanitize_agent_label(value)


def test_default_has_no_label():
    assert MCPSettings(_env_file=None).MCP_AGENT_LABEL is None
