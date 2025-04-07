import { Search } from "./components/search"
import { SearchResults } from "./components/search-results"

export default function Home() {
  return (
    <main className="min-h-screen bg-white">
      <div className="container mx-auto px-4 py-12 max-w-4xl">
        <header className="mb-12 text-center">
          <h1 className="text-3xl font-bold tracking-tight text-gray-900 mb-2">NAICS Code Finder</h1>
          <p className="text-gray-600">Find the most accurate industry classification for your business</p>
        </header>
        <Search />
        <SearchResults />
      </div>
    </main>
  )
}

