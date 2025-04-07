"use client"

import type React from "react"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Globe, FileText } from "lucide-react"

export function Search() {
  const [inputMode, setInputMode] = useState<"text" | "url">("text")
  const [textInput, setTextInput] = useState("We grow and sell potted plants and trees directly to customers")
  const [urlInput, setUrlInput] = useState("")

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    // In a real application, this would trigger the search with the appropriate input
    if (inputMode === "text") {
      console.log("Searching with business description:", textInput)
    } else {
      console.log("Fetching business description from URL:", urlInput)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mb-8">
      <div className="mb-4 flex justify-center">
        <Tabs
          defaultValue="text"
          value={inputMode}
          onValueChange={(value) => setInputMode(value as "text" | "url")}
          className="w-full max-w-md"
        >
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="text" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              <span>Business Description</span>
            </TabsTrigger>
            <TabsTrigger value="url" className="flex items-center gap-2">
              <Globe className="h-4 w-4" />
              <span>Website URL</span>
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </div>

      <div className="flex flex-col sm:flex-row gap-3">
        {inputMode === "text" ? (
          <Input
            className="flex-1 border-2 border-gray-300 py-6 px-4 text-lg rounded-lg"
            placeholder="Describe your business activities..."
            value={textInput}
            onChange={(e) => setTextInput(e.target.value)}
          />
        ) : (
          <Input
            className="flex-1 border-2 border-gray-300 py-6 px-4 text-lg rounded-lg"
            placeholder="Enter your business website URL..."
            type="url"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
          />
        )}
        <Button type="submit" className="bg-gray-900 hover:bg-gray-800 text-white py-6 px-8 text-lg font-medium">
          Submit
        </Button>
      </div>

      {inputMode === "url" && (
        <p className="mt-2 text-sm text-gray-500">
          We'll analyze your website content to determine the most appropriate NAICS code.
        </p>
      )}
    </form>
  )
}

