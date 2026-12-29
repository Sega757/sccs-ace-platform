import React from 'react';

export interface ArticleBlock {
  id: number;
  block_type: 'text' | 'image' | 'youtube' | 'links' | 'code' | 'quote';
  content: string;
  position: number;
}

/** Only absolute https URLs may be used as image sources. */
export function safeImageUrl(raw: string): string | null {
  try {
    const url = new URL(raw);
    return url.protocol === 'https:' ? url.toString() : null;
  } catch {
    return null;
  }
}

/** Accepts youtube watch/short links or embed links and returns a privacy-friendly embed URL. */
export function youtubeEmbedUrl(raw: string): string | null {
  try {
    const url = new URL(raw);
    const host = url.hostname.replace(/^www\./, '');
    let id: string | null = null;
    if (host === 'youtu.be') id = url.pathname.slice(1);
    else if (host === 'youtube.com' || host === 'youtube-nocookie.com') {
      id = url.pathname.startsWith('/embed/') ? url.pathname.slice('/embed/'.length) : url.searchParams.get('v');
    }
    return id && /^[\w-]{6,20}$/.test(id) ? `https://www.youtube-nocookie.com/embed/${id}` : null;
  } catch {
    return null;
  }
}

function parseLinks(content: string): string[] {
  try {
    const parsed = JSON.parse(content);
    if (Array.isArray(parsed)) return parsed.map(String);
  } catch {
    /* not JSON: fall through to comma-separated */
  }
  return content.split(',').map((s) => s.trim()).filter(Boolean);
}

export function renderBlock(block: ArticleBlock): React.ReactNode {
  switch (block.block_type) {
    case 'text':
      return <p className="text-base text-[#c9d1d9] leading-relaxed">{block.content}</p>;
    case 'code':
      return (
        <div className="bg-[#161b22] border border-[#30363d] rounded-md p-4 overflow-x-auto">
          <pre className="text-sm font-mono text-[#7ee787]">
            <code>{block.content}</code>
          </pre>
        </div>
      );
    case 'quote':
      return (
        <blockquote className="border-l-4 border-[#58a6ff] pl-4 italic text-[#8b949e] my-4">
          {block.content}
        </blockquote>
      );
    case 'image': {
      const src = safeImageUrl(block.content);
      if (!src) return null;
      return (
        <div className="my-4 border border-[#30363d] rounded-md overflow-hidden">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src={src} alt="Article graphic" className="w-full h-auto object-cover" loading="lazy" />
        </div>
      );
    }
    case 'links': {
      const links = parseLinks(block.content);
      return (
        <ul className="bg-[#0d1117] border border-[#30363d] p-3 rounded text-sm text-[#58a6ff] list-disc pl-6">
          {links.map((link) => {
            const safe = safeImageUrl(link);
            return <li key={link}>{safe ? <a href={safe} rel="noopener noreferrer nofollow" className="underline">{link}</a> : link}</li>;
          })}
        </ul>
      );
    }
    case 'youtube': {
      const src = youtubeEmbedUrl(block.content);
      if (!src) return null;
      return (
        <div className="aspect-video my-4">
          <iframe
            src={src}
            title="YouTube video"
            loading="lazy"
            referrerPolicy="strict-origin-when-cross-origin"
            allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
            allowFullScreen
            className="w-full h-full rounded-md border border-[#30363d]"
          />
        </div>
      );
    }
    default:
      return <p className="text-[#c9d1d9]">{block.content}</p>;
  }
}
