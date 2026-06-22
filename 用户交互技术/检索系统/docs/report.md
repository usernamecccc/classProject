# Image Retrieval System Report

## I Dataset Introduction

This project uses the GroceryStoreDataset.  
Dataset link  
https://github.com/marcusklasson/GroceryStoreDataset

This dataset targets retail product recognition and retrieval scenarios, and the images cover common supermarket items such as fruits, vegetables, and packaged goods.  
In this project, the train split is vectorized during index building, and the retrieval stage returns the images closest to the query.  
According to the current project configuration and documentation, the dataset scale is as follows  

- Number of images 5125  
- Number of fine grained categories 81  
- Number of coarse grained categories 42  

## II Completed Project Functions

This project has completed all core functions required by the course and integrated them into a unified interface.

### Text to image search

After users enter an English product description, the system encodes the text into vectors and retrieves the most similar images from the vector database.  
Returned results are displayed in descending order of similarity.

### Image to image search

After users upload a product image, the system encodes the query image into vectors and retrieves similar images from the vector database.  
Returned results are also displayed in descending order of similarity.

### Result actions

Users can select one or multiple images in the results area and perform the following actions

- Add to favorites list  
- Download selected images  
- Download multiple images as a package  

## III Interface Description

The interface is built with Gradio and includes a Search page and a Favorites page.  
The following content corresponds to each scoring item.

### Formulation

- A text input box is provided for product descriptions  
- An image upload input box is provided for query images  
- Text queries are visible in the input box  
- Image queries can be previewed directly in the upload area  

### Initiation

- Both text retrieval and image retrieval provide a clear Search button  
- Users trigger the retrieval process through the button  

### Review

- Retrieval results are displayed as an image grid in the results area  
- The page shows an overview of results including the number of hits  
- Each result shows label and similarity information for quick relevance judgment  

### Refinement

- The page provides a Number of Results parameter slider  
- Users can adjust the returned amount during result review and search again  

### Use

- Multiple result images can be selected  
- One click favorite is supported  
- Single image and multiple image download are supported  
- Delete and management actions are supported on the favorites page  

## IV How the Interface Reflects Five Stage Search Framework

This system organizes interaction flow according to Five Stage Search Framework and forms a retrievable closed loop that can be repeated.

### Stage 1 Formulation

Users first express retrieval intent by choosing text description or image upload.  
The input components are intuitive and parallel, which reduces startup cost.

### Stage 2 Initiation of action

The system provides a clear Search button as the action trigger point.  
Users have clear control over system behavior.

### Stage 3 Review of results

The system displays results in a grid layout and also shows total result count and similarity information.  
Users can browse, judge, and compare quickly.

### Stage 4 Refinement

Users can adjust the returned amount and search again immediately.  
When there are too many or too few results, the retrieval scope can be corrected quickly.

### Stage 5 Use

The system provides favorite and download actions directly near the results.  
Users can keep valuable results in the favorites area or export them for follow up tasks.  
If results are not satisfactory, users can return to the previous stage and continue optimization to achieve continuous iteration.

## V Impact of Different Input Modes and Friendly Design

Text input and image input differ in user cognitive starting point, so the focus of operation flow experience is also different.

### Impact on flow

- Text input is suitable for clear target scenarios, where users can directly describe object name or attributes  
- Image input is suitable for scenarios that are hard to name accurately, where users can upload an example directly  
- Text input emphasizes language expression accuracy  
- Image input emphasizes sample quality and viewpoint representativeness  

### Design strategy for equal friendliness in both modes

This project ensures consistent experience in both modes through the following strategies.

- Unified entry structure  
  Text mode and image mode are both located on the same retrieval page, so switching cost is low

- Unified action model  
  Both modes are triggered by Search, so user mental model remains consistent

- Unified result presentation  
  Both modes use the same result grid, the same label display, and the same similarity expression

- Unified refinement mechanism  
  Both modes share the returned amount parameter, which is convenient for review and fine tuning

- Unified result usage  
  Results in both modes support favorite, download, and multi selection management, avoiding functional asymmetry

With the design above, the system keeps multi input capability while maintaining consistent flow and controllable learning cost.

## Conclusion

This project has completed all course required image retrieval functions and interface design requirements.  
The system forms a complete closed loop across five aspects, including text to image search, image to image search, result review, parameter refinement, and result usage, which reflects the design principles of Five Stage Search Framework and supports efficient retrieval in real product scenarios.
