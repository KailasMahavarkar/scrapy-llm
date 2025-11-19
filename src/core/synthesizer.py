"""
Data Synthesizer - Combines scraped data from multiple sources using LLM via OpenRouter.
"""
from typing import List, Dict, Any, Optional
import logging
from src.core.llm_base import LLMService
from src.config.settings import settings

logger = logging.getLogger(__name__)


# System prompt for data synthesis
SYNTHESIS_SYSTEM_PROMPT = """You are an expert data synthesis specialist. Your role is to create comprehensive, detailed documents by intelligently combining information from multiple web sources.

Core Principles:
- MAXIMIZE information retention - preserve all unique facts, insights, examples, statistics, and details
- EXPAND rather than summarize - synthesize means building a complete picture, not condensing
- Keep ALL unique information even if it appears in only one source
- Preserve specific examples, case studies, data points, and technical details
- Maintain depth and nuance from original sources
- Only remove true duplicates (exact same information stated multiple times)

Quality Standards:
- Organize content into logical, detailed sections and subsections
- Create smooth transitions and narrative flow between concepts
- Resolve contradictions by presenting different perspectives or noting conflicts
- Cite sources for specific claims, statistics, or unique insights
- Use markdown formatting with clear hierarchy (H1, H2, H3)
- Include relevant context and background information
- Preserve technical terminology and specific details

Output Format:
- Begin with a brief executive summary (2-3 sentences)
- Follow with comprehensive sections covering all aspects
- Use subsections to organize related information
- Include examples, case studies, and specific details from sources
- End with key takeaways or implications if appropriate"""


# User prompt template for data synthesis
SYNTHESIS_USER_PROMPT_TEMPLATE = """Topic: **{topic}**

You have {source_count} sources containing valuable information about this topic. Your task is to create a COMPREHENSIVE, DETAILED synthesis that preserves maximum information while organizing it coherently.

{sources_text}

{separator}

## SYNTHESIS REQUIREMENTS:

### Information Retention (CRITICAL):
1. Include ALL unique facts, concepts, and insights from every source
2. Preserve specific examples, statistics, quotes, and technical details
3. Keep information even if mentioned in only one source (it's still valuable)
4. Expand on concepts by combining complementary information
5. Only eliminate exact duplicates - similar information from different angles should be kept

### Organization:
1. Create a logical structure with main sections and subsections
2. Group related concepts together across sources
3. Build from foundational concepts to advanced details
4. Use clear hierarchical headings (##, ###, ####)

### Synthesis Approach:
1. Identify main themes and create comprehensive sections for each
2. Within each section, integrate information from all relevant sources
3. Add context and transitions to create narrative flow
4. Present different perspectives when sources vary
5. Note contradictions explicitly: "Source X suggests..., while Source Y indicates..."
6. Cross-reference related concepts mentioned in different sources

### Quality Enhancement:
1. Begin with a concise executive summary (2-3 sentences)
2. Ensure each section is detailed and informative
3. Preserve technical accuracy and specific terminology
4. Include practical examples and use cases where available
5. Cite sources inline using [Source N] notation for specific claims
6. End with "Key Takeaways" section highlighting crucial points

### Output Goal:
Create a document that is MORE INFORMATIVE than reading sources individually by:
- Organizing information logically
- Removing only exact duplicates
- Creating connections between concepts
- Providing comprehensive coverage of all aspects
- Maintaining depth and detail throughout

Generate the comprehensive synthesized document now:"""


class DataSynthesizer:
    """Synthesizes scraped data from multiple sources using LLM."""

    def __init__(self):
        """Initialize data synthesizer."""
        self.llm_service = LLMService()

    async def synthesize_scraped_data(
        self,
        scraped_data: List[Dict[str, Any]],
        topic: str
    ) -> tuple[str, Dict[str, Any]]:
        """
        Synthesize scraped data from multiple sources into a cohesive output.

        Args:
            scraped_data: List of scraped data dictionaries with 'url', 'title', 'content'
            topic: Topic/query for context

        Returns:
            Tuple of (synthesized_content, metadata)
        """
        logger.info(f"Synthesizing {len(scraped_data)} sources for topic: {topic}")

        # Prepare sources text with all scraped data
        sources_text = ""
        total_content_length = 0

        for i, data in enumerate(scraped_data, 1):
            title = data.get("title", "Untitled")
            url = data.get("url", "")
            content = data.get("content", "")

            # Increase content limit to preserve more information
            limit = settings.max_source_chars
            content_chunk = content[:limit] if len(content) > limit else content
            total_content_length += len(content_chunk)

            sources_text += f"\n\n{'='*80}\n"
            sources_text += f"SOURCE {i}: {title}\n"
            sources_text += f"URL: {url}\n"
            sources_text += f"{'='*80}\n"
            sources_text += f"{content_chunk}\n"

        # Format user prompt with actual data
        separator = '=' * 80
        user_prompt = SYNTHESIS_USER_PROMPT_TEMPLATE.format(
            topic=topic,
            source_count=len(scraped_data),
            sources_text=sources_text,
            separator=separator
        )

        # Call LLM via llm_base (uses anthropic/claude-3.5-sonnet by default)
        try:
            synthesized_content, llm_metadata = await self.llm_service.call_llm(
                provider_key="anthropic",  # Use Claude Sonnet for synthesis
                system_prompt=SYNTHESIS_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.5,  # Slightly lower for better consistency
                max_tokens=16000  # Increased to allow longer outputs
            )

            # Combine metadata
            metadata = {
                **llm_metadata,
                "sources_count": len(scraped_data),
                "topic": topic,
                "total_source_chars": total_content_length,
                "synthesis_ratio": len(synthesized_content) / max(total_content_length, 1)
            }

            logger.info(
                f"Synthesized content: {len(synthesized_content)} characters "
                f"from {total_content_length} source characters "
                f"(ratio: {metadata['synthesis_ratio']:.2f})"
            )

            return synthesized_content, metadata

        except Exception as e:
            logger.error(f"Error synthesizing data: {e}")
            raise
