// Laboratory readback of the compiled Gamescope ReShade vertex and pixel entry points.
// Uses Kedavra's Vulkan device, staging, sampler and image allocation helpers.
#include "kfg_vk.h"
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do { if ((x)!=VK_SUCCESS) {fprintf(stderr,"failed at line %d\n",__LINE__);return 1;} } while(0)
int main(int argc,char **argv) {
    if(argc!=3 && argc!=5)return 1;
    const unsigned w=argc==5?atoi(argv[3]):1280,h=argc==5?atoi(argv[4]):800;
    kfg_vk vk;
    if(kfg_vk_init(&vk,argv[1],0))return 1;
    VkDevice d=vk.device;
    kfg_vk_image src,dst;
    VkFormat fmt=VK_FORMAT_R8G8B8A8_UNORM;
    if(kfg_vk_image_create(&vk,&src,fmt,w,h)||kfg_vk_image_create(&vk,&dst,fmt,w,h))return 1;
    unsigned char *rgba=malloc(w*h*4);
    if(fread(rgba,4,w*h,stdin)!=w*h||kfg_vk_upload_rgba8(&vk,&src,rgba))return 1;
    FILE *f=fopen(argv[2],"rb");if(!f)return 1;
    fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);
    uint32_t *words=malloc(n);if(fread(words,1,n,f)!=n)return 1;fclose(f);
    VkShaderModule mod;
    CHECK(vkCreateShaderModule(d,&(VkShaderModuleCreateInfo){.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=n,.pCode=words},0,&mod));
    VkDescriptorSetLayoutBinding binding={0,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_FRAGMENT_BIT,0};
    VkDescriptorSetLayout layouts[2];
    for(int i=0;i<2;i++) CHECK(vkCreateDescriptorSetLayout(d,&(VkDescriptorSetLayoutCreateInfo){.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO,.bindingCount=i,.pBindings=&binding},0,&layouts[i]));
    VkPipelineLayout layout;
    CHECK(vkCreatePipelineLayout(d,&(VkPipelineLayoutCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,.setLayoutCount=2,.pSetLayouts=layouts},0,&layout));
    VkAttachmentDescription attach={.format=fmt,.samples=1,.loadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,.initialLayout=VK_IMAGE_LAYOUT_GENERAL,.finalLayout=VK_IMAGE_LAYOUT_GENERAL};
    VkAttachmentReference ref={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&ref};
    VkRenderPass pass;
    CHECK(vkCreateRenderPass(d,&(VkRenderPassCreateInfo){.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&attach,.subpassCount=1,.pSubpasses=&sub},0,&pass));
    VkFramebuffer fb;
    CHECK(vkCreateFramebuffer(d,&(VkFramebufferCreateInfo){.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=pass,.attachmentCount=1,.pAttachments=&dst.view,.width=w,.height=h,.layers=1},0,&fb));
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=mod,.pName="F__BladeVS"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=mod,.pName="F__BladePS"}};
    VkViewport vp={0,h,w,-(float)h,0,1};VkRect2D rect={{0,0},{w,h}};
    VkPipelineColorBlendAttachmentState blend={.colorWriteMask=15};
    VkGraphicsPipelineCreateInfo ci={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=stages,.layout=layout,.renderPass=pass,
        .pVertexInputState=&(VkPipelineVertexInputStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO},
        .pInputAssemblyState=&(VkPipelineInputAssemblyStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST},
        .pViewportState=&(VkPipelineViewportStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,.viewportCount=1,.pViewports=&vp,.scissorCount=1,.pScissors=&rect},
        .pRasterizationState=&(VkPipelineRasterizationStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,.lineWidth=1},
        .pMultisampleState=&(VkPipelineMultisampleStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,.rasterizationSamples=1},
        .pColorBlendState=&(VkPipelineColorBlendStateCreateInfo){.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,.attachmentCount=1,.pAttachments=&blend}};
    VkPipeline pipe;CHECK(vkCreateGraphicsPipelines(d,0,1,&ci,0,&pipe));
    kfg_vk_begin(&vk);
    VkDescriptorSet set;CHECK(vkAllocateDescriptorSets(d,&(VkDescriptorSetAllocateInfo){.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=vk.dpool,.descriptorSetCount=1,.pSetLayouts=&layouts[1]},&set));
    VkDescriptorImageInfo info={vk.sampler_nearest,src.view,VK_IMAGE_LAYOUT_GENERAL};
    VkWriteDescriptorSet write={.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET,.dstSet=set,.descriptorCount=1,.descriptorType=binding.descriptorType,.pImageInfo=&info};
    vkUpdateDescriptorSets(d,1,&write,0,0);
    int repeats=getenv("BLADE_TIMING")?12:1;
    for(int k=0;k<repeats;k++) {
    if(k) {
        // kfg_vk_begin resets the descriptor pool, so allocate the set again.
        kfg_vk_begin(&vk);
        CHECK(vkAllocateDescriptorSets(d,&(VkDescriptorSetAllocateInfo){.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO,.descriptorPool=vk.dpool,.descriptorSetCount=1,.pSetLayouts=&layouts[1]},&set));
        write.dstSet=set;
        vkUpdateDescriptorSets(d,1,&write,0,0);
    }
    if(vk.timestamps) vkCmdWriteTimestamp(vk.cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,vk.queries,0);
    vkCmdBeginRenderPass(vk.cmd,&(VkRenderPassBeginInfo){.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=pass,.framebuffer=fb,.renderArea=rect},VK_SUBPASS_CONTENTS_INLINE);
    vkCmdBindPipeline(vk.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipe);
    vkCmdBindDescriptorSets(vk.cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,layout,1,1,&set,0,0);
    vkCmdDraw(vk.cmd,3,1,0,0);vkCmdEndRenderPass(vk.cmd);
    if(vk.timestamps) vkCmdWriteTimestamp(vk.cmd,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,vk.queries,1);
    if(kfg_vk_submit_wait(&vk))return 1;
    if(vk.timestamps && repeats>1) {
        uint64_t stamp[2];
        CHECK(vkGetQueryPoolResults(d,vk.queries,0,2,sizeof stamp,stamp,8,VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WAIT_BIT));
        fprintf(stderr,"%.5f\n",(stamp[1]-stamp[0])*vk.timestamp_period_ns/1e6);
    }
    }
    if(kfg_vk_download_rgba8(&vk,&dst,rgba))return 1;
    return fwrite(rgba,4,w*h,stdout)!=w*h;
}
